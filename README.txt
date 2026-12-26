Apply from the UDA voting repository root:
  git apply --check uda-membership-prefix.patch
  git apply uda-membership-prefix.patch
Commit app.py and redeploy uda_voting_system.
The voter form displays UDA + National ID for existing and new records. New registrations generate that value on the server. Existing stored membership numbers are not bulk rewritten.
