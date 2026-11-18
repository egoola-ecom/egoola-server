#!/usr/bin/env bash
# The buyer's own API (/buyer/me/...): profile edits, avatar, and password.
# Unlike a seller there's no "locked but can still log in" state and no
# profile change log table for a buyer — a suspended buyer simply can't get
# a token at all (see User.LOGIN_STATUSES).
set -uo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"
BASE="$SMOKE_BASE/api/v1"
PASS=0; FAIL=0
check() { if [ "$2" == "$3" ]; then echo "OK   $1 (got $3)"; PASS=$((PASS+1)); else echo "FAIL $1 (expected $2, got $3)"; FAIL=$((FAIL+1)); fi; }
code() { echo "$1" | tail -1; }
body() { echo "$1" | sed '$d'; }
py() { python -c "import sys,json;d=json.load(sys.stdin);print($1)" 2>/dev/null; }
breq() { curl -s -w '\n%{http_code}' -X "$1" "$BASE$2" -H "Authorization: Bearer $BT" -H "Content-Type: application/json" ${3:+-d "$3"}; }
bmulti() { local m="$1" path="$2"; shift 2; curl -s -w '\n%{http_code}' -X "$m" "$BASE$path" -H "Authorization: Bearer $BT" "$@"; }

cp "$SCRATCH/t.png" "$SCRATCH/avatar1.png"; cp "$SCRATCH/t.png" "$SCRATCH/avatar2.png"
echo "just text" > "$SCRATCH/note.txt"
PNG="image/png"

TOKEN=$(curl -s -X POST "$BASE/auth/admin/login/" -H "Content-Type: application/json" -d '{"email":"test.admin@egoola.com","password":"Test@12345"}' | py "d['access']")
[ -n "$TOKEN" ] && echo "OK   admin login" && PASS=$((PASS+1))

register() { # name email phone
  curl -s -w '\n%{http_code}' -X POST $BASE/auth/buyer/register/ --form-string "name=$1" --form-string "email=$2" --form-string "phone=$3" --form-string "password=Buy@12345"
}
R=$(register "Smoke Self Buyer One" smoke.self.buyer1@example.com +8801700096001); B1=$(body "$R" | py "d['id']")
check "register buyer one" 201 "$(code "$R")"
L=$(curl -s -X POST $BASE/auth/buyer/login/ -H 'Content-Type: application/json' -d '{"email":"smoke.self.buyer1@example.com","password":"Buy@12345"}')
BT=$(echo "$L" | py "d['access']")

echo "=== Access ==="
check "no token -> 401" 401 "$(curl -s -o /dev/null -w '%{http_code}' $BASE/buyer/me/)"
check "admin token -> 403" 403 "$(curl -s -o /dev/null -w '%{http_code}' $BASE/buyer/me/ -H "Authorization: Bearer $TOKEN")"
ST=$(curl -s -X POST $BASE/auth/seller/login/ -H 'Content-Type: application/json' -d '{"phone":"0100000002","password":"Test@12345"}' | py "d.get('access','')")
check "seller token -> 403" 403 "$(curl -s -o /dev/null -w '%{http_code}' $BASE/buyer/me/ -H "Authorization: Bearer $ST")"
for path in me me/avatar me/change-password; do
  check "no token on /buyer/$path/ -> 401" 401 "$(curl -s -o /dev/null -w '%{http_code}' -X POST $BASE/buyer/$path/)"
done

echo "=== GET /buyer/me/ ==="
R=$(breq GET /buyer/me/)
check "own id" "$B1" "$(body "$R" | py "d['id']")"
check "no password in the response" "None" "$(body "$R" | py "d.get('password')")"
check "status is active" active "$(body "$R" | py "d['status']")"
check "wallet starts at 0.00" "0.00" "$(body "$R" | py "d['wallet_balance']")"
check "no avatar yet" "None" "$(body "$R" | py "d['profile_pic_url']")"

echo "=== Editing the profile ==="
R=$(breq PATCH /buyer/me/ '{"name":"Smoke Self Buyer One Renamed","description":"Loves gigs","address_line":"House 9"}')
check "edit name/description/address" 200 "$(code "$R")"
check "name changed" "Smoke Self Buyer One Renamed" "$(body "$R" | py "d['name']")"
check "description changed" "Loves gigs" "$(body "$R" | py "d['description']")"
check "same email is accepted" 200 "$(code "$(breq PATCH /buyer/me/ '{"email":"smoke.self.buyer1@example.com"}')")"
check "different email -> 400" 400 "$(code "$(breq PATCH /buyer/me/ '{"email":"smoke.self.other@example.com"}')")"
check "email error says so" "['Email cannot be changed.']" "$(body "$(breq PATCH /buyer/me/ '{"email":"smoke.self.other@example.com"}')" | py "d['email']")"
check "same phone is accepted" 200 "$(code "$(breq PATCH /buyer/me/ '{"phone":"+8801700096001"}')")"
check "different phone -> 400" 400 "$(code "$(breq PATCH /buyer/me/ '{"phone":"+8801700096999"}')")"
check "blank name -> 400" 400 "$(code "$(breq PATCH /buyer/me/ '{"name":""}')")"
R=$(breq PATCH /buyer/me/ '{"skills":["cooking","design"],"educations":["BSc"]}')
check "edit skills/educations" 200 "$(code "$R")"
check "skills stored" "['cooking', 'design']" "$(body "$R" | py "d['skills']")"
R=$(breq PATCH /buyer/me/ '{"status":"suspended","wallet_balance":"999.00"}')
check "status/wallet in the body are ignored" "200 active 0.00" "$(code "$R") $(body "$R" | py "d['status']") $(body "$R" | py "d['wallet_balance']")"
check "empty PATCH is fine" 200 "$(code "$(breq PATCH /buyer/me/ '{}')")"

echo "=== Avatar (multipart) ==="
R=$(bmulti POST /buyer/me/avatar/ -F "image=@$SCRATCH/avatar1.png;type=$PNG")
check "upload avatar" 200 "$(code "$R")"
check "avatar url set" True "$(body "$R" | py "bool(d['profile_pic_url'])")"
PIC1=$(body "$R" | py "d['profile_pic_url']")
check "text file as avatar -> 400" 400 "$(code "$(bmulti POST /buyer/me/avatar/ -F "image=@$SCRATCH/note.txt;type=text/plain")")"
R=$(bmulti PUT /buyer/me/avatar/ -F "image=@$SCRATCH/avatar2.png;type=$PNG")
check "replace avatar via PUT" 200 "$(code "$R")"
PIC2=$(body "$R" | py "d['profile_pic_url']")
check "new avatar url differs" True "$([ "$PIC1" != "$PIC2" ] && echo True)"
fx() { # fx <media-root-relative-path>  -> True/False exists on disk
  (cd "$SERVER_DIR" && uv run manage.py shell -c "
import os
from django.conf import settings
print('FX', os.path.exists(os.path.join(settings.MEDIA_ROOT, '$1')))" 2>&1 | grep '^FX ' | cut -d' ' -f2)
}
PIC1_PATH=$(echo "$PIC1" | sed 's#^/media/##')
PIC2_PATH=$(echo "$PIC2" | sed 's#^/media/##')
check "old avatar file removed, new one kept" "False True" "$(fx "$PIC1_PATH") $(fx "$PIC2_PATH")"
R=$(breq DELETE /buyer/me/avatar/)
check "delete avatar -> 200, url cleared" "200 None" "$(code "$R") $(body "$R" | py "d['profile_pic_url']")"
check "deleted avatar file removed from disk" False "$(fx "$PIC2_PATH")"
check "deleting again is a no-op, not an error" 200 "$(code "$(breq DELETE /buyer/me/avatar/)")"

echo "=== Change password ==="
check "wrong current password -> 400" 400 "$(code "$(breq POST /buyer/me/change-password/ '{"current_password":"Nope@12345","new_password":"Better@2468"}')")"
check "weak new password -> 400" 400 "$(code "$(breq POST /buyer/me/change-password/ '{"current_password":"Buy@12345","new_password":"abc1"}')")"
check "same password -> 400" 400 "$(code "$(breq POST /buyer/me/change-password/ '{"current_password":"Buy@12345","new_password":"Buy@12345"}')")"
check "missing fields -> 400" 400 "$(code "$(breq POST /buyer/me/change-password/ '{}')")"
check "change password" 200 "$(code "$(breq POST /buyer/me/change-password/ '{"current_password":"Buy@12345","new_password":"Better@2468"}')")"
check "old password no longer works" 401 "$(curl -s -o /dev/null -w '%{http_code}' -X POST $BASE/auth/buyer/login/ -H 'Content-Type: application/json' -d '{"email":"smoke.self.buyer1@example.com","password":"Buy@12345"}')"
check "new password works" 200 "$(curl -s -o /dev/null -w '%{http_code}' -X POST $BASE/auth/buyer/login/ -H 'Content-Type: application/json' -d '{"email":"smoke.self.buyer1@example.com","password":"Better@2468"}')"

echo "=== Tracker fields stamped on every self-edit ==="
cd "$SERVER_DIR"
TRACK=$(uv run manage.py shell -c "
from apps.accounts.models import User
u = User.objects.get(pk=$B1)
print('TRACK', u.updated_by, u.updater_type, bool(u.updater_name))
" 2>&1 | grep '^TRACK')
check "updated_by/updater_type/updater_name all set" "TRACK $B1 user True" "$TRACK"

echo "=== Suspended: no access at all ==="
check "admin suspends the buyer" 200 "$(curl -s -o /dev/null -w '%{http_code}' -X PATCH $BASE/accounts/buyers/$B1/ -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" -d '{"status":"suspended"}')"
check "old token -> 401" 401 "$(code "$(breq GET /buyer/me/)")"
check "login -> 401" 401 "$(curl -s -o /dev/null -w '%{http_code}' -X POST $BASE/auth/buyer/login/ -H 'Content-Type: application/json' -d '{"email":"smoke.self.buyer1@example.com","password":"Better@2468"}')"

echo "=== Cleanup ==="
curl -s -o /dev/null -X DELETE $BASE/accounts/buyers/$B1/ -H "Authorization: Bearer $TOKEN"

echo
echo "RESULT: $PASS passed, $FAIL failed"
