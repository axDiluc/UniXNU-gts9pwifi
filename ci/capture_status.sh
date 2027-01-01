#!/bin/sh
# CCACHE hook: preserve the original compiler invocation.
for arg do
  case "$arg" in
    *status.c|*vm_compressor_backing_store.c) exec python3 "$(dirname "$0")/capture_status.py" "$@" ;;
  esac
done
exec "$@"
