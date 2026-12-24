# Turn the `/*` block of public/_headers (Cloudflare Pages syntax) into Caddy
# `header` subdirectives for the E2E image (frontend/Dockerfile, target web), so
# the security headers and the CSP hash live in one file.
#   "  ! Name"        -> "-Name"           (remove a header)
#   "  Name: value"   -> "Name \"value\""  (set a header)
/^\/\*/ { inblock = 1; next }
inblock && /^[^ ]/ { inblock = 0 }
inblock && /^  ! / { sub(/^  ! /, ""); print "-" $0; next }
inblock && /^  [A-Za-z-]+:/ {
  line = $0; sub(/^  /, "", line)
  name = line; sub(/:.*/, "", name)
  val = line; sub(/^[^:]*: */, "", val); gsub(/"/, "\\\"", val)
  print name " \"" val "\""
}
