// JNI bridge between dev.yazhi.avai.app.local.LlamaEngine and llama.cpp.
//
// One handle = one model + one context. Kotlin serialises calls (OnDeviceModel
// holds a mutex), so nothing here is shared between threads. Text crosses the
// boundary as raw UTF-8 bytes, never as JNI "modified UTF-8" strings, and each
// generated piece goes back as bytes too: a piece can end inside a Tamil letter
// and the Kotlin side (Utf8Stream) joins them.

#include <jni.h>
#include <android/log.h>

#include <algorithm>
#include <string>
#include <vector>

#include "llama.h"

#define TAG "avai-llama"
#define LOGE(...) __android_log_print(ANDROID_LOG_ERROR, TAG, __VA_ARGS__)
#define LOGI(...) __android_log_print(ANDROID_LOG_INFO, TAG, __VA_ARGS__)

namespace {

// Must match LlamaEngine.Status in Kotlin.
constexpr jint OK = 0;
constexpr jint ERR_TEMPLATE = -1;
constexpr jint ERR_PROMPT_TOO_LONG = -2;
constexpr jint ERR_DECODE = -3;
constexpr jint ERR_TOKENIZE = -4;

struct Session {
    llama_model *model = nullptr;
    llama_context *ctx = nullptr;
    const llama_vocab *vocab = nullptr;
    std::string tmpl;  // the model's own chat template, or "chatml"
};

void log_to_android(ggml_log_level level, const char *text, void *) {
    if (level >= GGML_LOG_LEVEL_WARN) __android_log_print(ANDROID_LOG_WARN, TAG, "%s", text);
}

std::string bytes_to_string(JNIEnv *env, jbyteArray arr) {
    const jsize n = env->GetArrayLength(arr);
    std::string out(static_cast<size_t>(n), '\0');
    env->GetByteArrayRegion(arr, 0, n, reinterpret_cast<jbyte *>(out.data()));
    return out;
}

bool apply_template(const Session &s, const std::vector<llama_chat_message> &chat, std::string &out) {
    size_t cap = 1024;
    for (const auto &m : chat) cap += 2 * std::char_traits<char>::length(m.content);
    std::vector<char> buf(cap);
    int32_t n = llama_chat_apply_template(s.tmpl.c_str(), chat.data(), chat.size(), true, buf.data(), (int32_t) buf.size());
    if (n > (int32_t) buf.size()) {
        buf.resize((size_t) n);
        n = llama_chat_apply_template(s.tmpl.c_str(), chat.data(), chat.size(), true, buf.data(), (int32_t) buf.size());
    }
    if (n < 0) return false;
    out.assign(buf.data(), (size_t) n);
    return true;
}

}  // namespace

extern "C" JNIEXPORT jlong JNICALL
Java_dev_yazhi_avai_app_local_LlamaEngine_nativeLoad(JNIEnv *env, jclass, jstring jpath, jint n_ctx, jint n_threads) {
    static bool backend_ready = false;
    if (!backend_ready) {
        llama_log_set(log_to_android, nullptr);
        llama_backend_init();
        backend_ready = true;
    }

    const char *path = env->GetStringUTFChars(jpath, nullptr);  // app-private path, ASCII
    llama_model_params mp = llama_model_default_params();
    mp.n_gpu_layers = 0;  // CPU only: the same behaviour on every phone
    llama_model *model = llama_model_load_from_file(path, mp);
    env->ReleaseStringUTFChars(jpath, path);
    if (!model) {
        LOGE("model load failed");
        return 0;
    }

    llama_context_params cp = llama_context_default_params();
    cp.n_ctx = (uint32_t) n_ctx;
    cp.n_batch = 512;
    cp.n_threads = n_threads;
    cp.n_threads_batch = n_threads;
    llama_context *ctx = llama_init_from_model(model, cp);
    if (!ctx) {
        LOGE("context init failed (n_ctx=%d)", n_ctx);
        llama_model_free(model);
        return 0;
    }

    auto *s = new Session();
    s->model = model;
    s->ctx = ctx;
    s->vocab = llama_model_get_vocab(model);
    const char *t = llama_model_chat_template(model, nullptr);
    s->tmpl = t ? t : "chatml";
    LOGI("loaded: n_ctx=%d threads=%d", n_ctx, n_threads);
    return reinterpret_cast<jlong>(s);
}

extern "C" JNIEXPORT void JNICALL
Java_dev_yazhi_avai_app_local_LlamaEngine_nativeFree(JNIEnv *, jclass, jlong handle) {
    auto *s = reinterpret_cast<Session *>(handle);
    if (!s) return;
    llama_free(s->ctx);
    llama_model_free(s->model);
    delete s;
}

extern "C" JNIEXPORT jint JNICALL
Java_dev_yazhi_avai_app_local_LlamaEngine_nativeGenerate(
        JNIEnv *env, jclass, jlong handle,
        jobjectArray jroles, jobjectArray jcontents,
        jfloat temperature, jint max_tokens, jobject sink) {
    auto *s = reinterpret_cast<Session *>(handle);

    // Messages -> the model's chat template.
    const jsize n_msg = env->GetArrayLength(jroles);
    std::vector<std::string> roles, contents;
    roles.reserve((size_t) n_msg);
    contents.reserve((size_t) n_msg);
    for (jsize i = 0; i < n_msg; i++) {
        auto r = (jbyteArray) env->GetObjectArrayElement(jroles, i);
        auto c = (jbyteArray) env->GetObjectArrayElement(jcontents, i);
        roles.push_back(bytes_to_string(env, r));
        contents.push_back(bytes_to_string(env, c));
        env->DeleteLocalRef(r);
        env->DeleteLocalRef(c);
    }
    std::vector<llama_chat_message> chat;
    for (size_t i = 0; i < roles.size(); i++) chat.push_back({roles[i].c_str(), contents[i].c_str()});

    std::string prompt;
    if (!apply_template(*s, chat, prompt)) {
        // A template llama.cpp cannot render: fall back to ChatML (Qwen's own format).
        s->tmpl = "chatml";
        if (!apply_template(*s, chat, prompt)) return ERR_TEMPLATE;
    }

    // Tokenize; the template already holds the special tokens.
    int32_t n = -llama_tokenize(s->vocab, prompt.data(), (int32_t) prompt.size(), nullptr, 0, true, true);
    if (n <= 0) return ERR_TOKENIZE;
    std::vector<llama_token> tokens((size_t) n);
    if (llama_tokenize(s->vocab, prompt.data(), (int32_t) prompt.size(), tokens.data(), n, true, true) < 0) {
        return ERR_TOKENIZE;
    }
    const int32_t n_ctx = (int32_t) llama_n_ctx(s->ctx);
    if (n + max_tokens > n_ctx) {
        LOGE("prompt %d + reply %d > context %d", n, max_tokens, n_ctx);
        return ERR_PROMPT_TOO_LONG;
    }

    // Every call starts from an empty cache: each pulavar turn is its own prompt.
    llama_memory_clear(llama_get_memory(s->ctx), true);

    const int32_t n_batch = (int32_t) llama_n_batch(s->ctx);
    for (int32_t at = 0; at < n; at += n_batch) {
        const int32_t len = std::min(n_batch, n - at);
        if (llama_decode(s->ctx, llama_batch_get_one(tokens.data() + at, len)) != 0) return ERR_DECODE;
    }

    llama_sampler *smpl = llama_sampler_chain_init(llama_sampler_chain_default_params());
    llama_sampler_chain_add(smpl, llama_sampler_init_penalties(llama_vocab_n_tokens(s->vocab), 64, 1.1f, 0.0f, 0.0f));
    llama_sampler_chain_add(smpl, llama_sampler_init_top_k(40));
    llama_sampler_chain_add(smpl, llama_sampler_init_top_p(0.9f, 1));
    llama_sampler_chain_add(smpl, llama_sampler_init_min_p(0.05f, 1));
    llama_sampler_chain_add(smpl, llama_sampler_init_temp(temperature));
    llama_sampler_chain_add(smpl, llama_sampler_init_dist(LLAMA_DEFAULT_SEED));

    jclass sink_class = env->GetObjectClass(sink);
    jmethodID on_piece = env->GetMethodID(sink_class, "onPiece", "([B)Z");

    jint status = OK;
    char piece[256];
    for (int32_t i = 0; i < max_tokens; i++) {
        llama_token tok = llama_sampler_sample(smpl, s->ctx, -1);
        if (llama_vocab_is_eog(s->vocab, tok)) break;

        const int32_t len = llama_token_to_piece(s->vocab, tok, piece, sizeof(piece), 0, false);
        if (len > 0) {
            jbyteArray out = env->NewByteArray(len);
            env->SetByteArrayRegion(out, 0, len, reinterpret_cast<const jbyte *>(piece));
            const jboolean go_on = env->CallBooleanMethod(sink, on_piece, out);
            env->DeleteLocalRef(out);
            if (env->ExceptionCheck() || !go_on) break;
        }
        if (llama_decode(s->ctx, llama_batch_get_one(&tok, 1)) != 0) {
            status = ERR_DECODE;
            break;
        }
    }
    llama_sampler_free(smpl);
    env->DeleteLocalRef(sink_class);
    return status;
}
