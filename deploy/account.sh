#!/usr/bin/env bash
# Examutor accounts on the private server. Email delivery is not set up yet, so sign-up emails never
# arrive; make accounts here instead (verified email, consented student profile, AI tutor on).
#   sudo deploy/account.sh create <email> <student nickname> [13-15|16-17|18+]
#   sudo deploy/account.sh reset-password <email>
# The password is generated and shown once.
source "$(dirname "$0")/lib.sh"
need_root; need_env
dc exec -T api python -m scripts.create_account "$@"
