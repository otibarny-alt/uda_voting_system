"""Run from the root of the UDA voting repository to update app.py in place."""
from pathlib import Path
import re

path = Path("app.py")
original = path.read_bytes()
newline = "\r\n" if b"\r\n" in original else "\n"
source = original.decode("utf-8").replace("\r\n", "\n")
if "def cache_dashboard_response(" in source:
    raise SystemExit("The results performance update is already present.")

helper = '''def cache_dashboard_response(snapshot_cache):
 """Reuse successful JSON results and serialize concurrent rebuilds per contest."""
 def decorate(view):
  lock=threading.Lock()
  responses={}

  @wraps(view)
  def cached_view():
   if not dashboard_api_authorized():
    return jsonify({"error":"Unauthorized"}),401
   party=requested_dashboard_party_code()
   with lock:
    now=time.monotonic()
    prior=responses.get(party)
    current_snapshot=snapshot_cache.get("payload")
    if prior and prior[2] is current_snapshot and current_snapshot is not None and now<prior[0]:
     return Response(prior[1],mimetype="application/json",
                     headers={"Cache-Control":"private, no-store"})
    response=app.make_response(view())
    if response.status_code==200 and response.is_json:
     responses[party]=(time.monotonic()+5,response.get_data(),snapshot_cache.get("payload"))
     response.headers["Cache-Control"]="private, no-store"
    return response
  return cached_view
 return decorate


'''
marker = "def dashboard_api_authorized():"
if source.count(marker) != 1:
    raise SystemExit("Could not locate the dashboard authorization helper. app.py was not changed.")
staged = source.replace(marker, helper + marker, 1)
for route, prefix in (
    ("governor", "GOV"), ("senator", "SEN"), ("woman_rep", "WOMAN_REP"),
    ("mna", "MNA"), ("mca", "MCA"), ("president", "PRES"),
):
    func = f"def api_dashboard_{route}():"
    if staged.count(func) != 1:
        raise SystemExit(f"Could not locate {func}. app.py was not changed.")
    staged = staged.replace(func, f"@cache_dashboard_response(_{prefix}_DASHBOARD_CACHE)\n{func}", 1)
    pattern = rf'^({prefix}_DASHBOARD_CACHE_SECONDS)=max\(30,int\(os\.getenv\("\1","120"\)\)\)$'
    staged = re.sub(pattern, r'\1=max(3,int(os.getenv("\1","10")))', staged, flags=re.M)
staged = staged.replace(">=_CANDIDATE_CATALOG_CACHE_SECONDS:", ">=CANDIDATE_CATALOG_CACHE_SECONDS:")
updated = staged.replace("\n", newline).encode("utf-8")
compile(updated, str(path), "exec")
path.write_bytes(updated)
print("Updated app.py. Review git diff before committing.")
