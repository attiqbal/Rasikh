#!/usr/bin/env bash
# Examutor accounts made by the owner on the server, for when sign-up emails are not delivered
# (EXAMUTOR_EMAIL_PROVIDER=console): verified email, consented student profile (the AI-tutor
# consent is recorded; whether the tutor is available follows the normal access rules).
#   sudo deploy/account.sh create <email> <student nickname> [13-15|16-17|18+]
#   sudo deploy/account.sh reset-password <email>
# The password is generated and shown once.
source "$(dirname "$0")/lib.sh"
need_root; need_env
dc exec -T api python -m scripts.create_account "$@"
