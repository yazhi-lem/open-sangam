import groovy.json.JsonGenerator
import groovy.json.JsonSlurper

// No plugins at the root on purpose. With AGP 9's built-in Kotlin, putting the
// Kotlin Gradle plugin on the root classpath while AGP loads in :app makes KGP
// unable to see AGP's classes ("Could not generate a decorated class for
// KotlinAndroidTarget"). Each module applies what it needs.

/**
 * The works the app carries. The verses are never typed into the app: this task
 * reads them from the Open Sangam corpus in ../data/texts/<work>/normalized and
 * writes one asset, so a pulavar can only quote what this file holds.
 */
val bundledWorks = listOf(
    "kurunthokai", "natrinai", "akananooru", "kalithokai", "purananooru", "thirukkural",
)

val corpusOut = layout.buildDirectory.dir("generated/corpus")

val packCorpus = tasks.register("packCorpus") {
    group = "avai"
    description = "Packs the bundled Sangam works into assets/corpus.json."
    val textsDir = rootProject.layout.projectDirectory.dir("../data/texts")
    bundledWorks.forEach { inputs.dir(textsDir.dir("$it/normalized")) }
    outputs.dir(corpusOut)
    doLast {
        val slurper = JsonSlurper()
        val signature = Regex("""\n\s*-\s*([^\n]+?)\.?\s*$""")
        val records = bundledWorks.flatMap { work ->
            textsDir.dir("$work/normalized").asFile.listFiles { f -> f.name.endsWith(".json") }!!
                .sortedBy { it.name }
                .map { file ->
                    @Suppress("UNCHECKED_CAST")
                    val r = slurper.parse(file, "UTF-8") as Map<String, Any?>
                    val text = (r["sangamTamil"] as String? ?: "").trim()
                    val poet = (r["poet"] as String?)?.trim()?.trimEnd('.')?.takeIf { it.isNotBlank() }
                        ?: signature.find(text)?.groupValues?.get(1)?.trim()
                    linkedMapOf(
                        "id" to r["id"],
                        "work" to work,
                        "number" to r["number"],
                        "tinai" to (r["tinai"] ?: "unknown"),
                        "poet" to poet,
                        "title" to r["title"],
                        "text" to text,
                        "urai" to (r["urai"] as String?)?.trim(),
                        "source" to r["source"],
                    )
                }
        }
        val json = JsonGenerator.Options().disableUnicodeEscaping().excludeNulls().build()
        val out = corpusOut.get().file("assets/corpus.json").asFile
        out.parentFile.mkdirs()
        out.writeText(json.toJson(records), Charsets.UTF_8)
        logger.lifecycle("packCorpus: ${records.size} records -> $out")
    }
}
