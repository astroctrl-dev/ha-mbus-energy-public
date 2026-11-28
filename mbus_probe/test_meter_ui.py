import tempfile
import threading
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import urlopen

from meter_registry import MeterRegistry
from meter_ui import serve, render_page
from i18n import LANGUAGES
from ui_translations import TRANSLATIONS, STATUS_TEXT


class IngressBoundaryTests(unittest.TestCase):
    def test_direct_container_request_is_denied(self):
        with tempfile.TemporaryDirectory() as directory:
            registry = MeterRegistry(Path(directory) / "meters.json")
            server = serve(registry, {"serial_port": "/dev/ttyUSB0"}, None,
                           threading.Lock(), threading.Event(), port=0)
            try:
                with self.assertRaises(HTTPError) as ctx:
                    urlopen(f"http://127.0.0.1:{server.server_port}/api/meters")
                self.assertEqual(ctx.exception.code, 403)
            finally:
                server.shutdown()
                server.server_close()

class PresentationTests(unittest.TestCase):
    def test_catalogue_complete_and_routes_preserved(self):
        for translations in TRANSLATIONS.values():
            self.assertEqual(set(translations), set(LANGUAGES))
            self.assertTrue(all(translations.values()))
        for language, title in (("en-GB", "M-Bus energy meters"), ("nb-NO", "M-Bus energimålere"),
                                ("nn-NO", "M-Bus-energimålarar"), ("de-DE", "M-Bus-Energiezähler")):
            page = render_page(language)
            self.assertIn('<html lang="' + language + '">', page)
            self.assertIn("<h1>" + title + "</h1>", page)
            for route in ("/api/meters", "/api/history", "/api/clock", "/api/address_search",
                          "/api/select", "/api/remove", "/api/export.xlsx"):
                self.assertIn("'" + route + "'", page)
            self.assertIn("confirm:true", page)
            self.assertIn("state.history.status === 'running'", page)

    def test_history_controls_and_section_order(self):
        page = render_page("en-GB")
        self.assertIn("'/api/stop_history'", page)
        self.assertIn('"/api/ack_history"', page)
        self.assertIn("state.history.manual_meter === item.meter_id", page)
        self.assertIn("details.dataset.meter = entry.alias", page)
        self.assertLess(page.index('id="available"'), page.index('id="selected"'))
        self.assertLess(page.index('id="selected"'), page.index('id="clock-status"'))
        self.assertLess(page.index('id="clock-status"'), page.index('id="history"'))
        self.assertLess(page.index('id="history"'), page.index('id="raw-status"'))

    def test_dynamic_translation_does_not_change_control_status(self):
        for translations in STATUS_TEXT.values():
            self.assertEqual(set(translations), set(LANGUAGES))
        for language in LANGUAGES:
            page = render_page(language)
            self.assertIn("localText(state.scan_status)", page)
            self.assertIn("localText(state.history.status)", page)
            self.assertIn("localText(state.clock.status)", page)
            self.assertIn("state.scan_status === 'running'", page)
            self.assertIn("state.history.captured_at_utc !== lastHistoryCapture", page)

    def test_configuration_translation_keys_match_schema(self):
        from pathlib import Path
        import re
        root = Path(__file__).parent
        schema = (root / "config.yaml").read_text(encoding="utf-8").split("schema:\n", 1)[1]
        expected = set(re.findall(r"^  ([a-z_]+):", schema, re.M))
        for language in ("en", "nb", "nn", "de"):
            source = (root / "translations" / (language + ".yaml")).read_text(encoding="utf-8")
            self.assertEqual(set(re.findall(r"^  ([a-z_]+):", source, re.M)), expected)
            self.assertEqual(source.count("    name:"), len(expected))
            self.assertEqual(source.count("    description:"), len(expected))

    def test_independent_ingress_and_export_use_english(self):
        import inspect
        source = inspect.getsource(serve)
        self.assertIn('render_page("en-GB")', source)
        self.assertIn('language="en-GB"', source)
        self.assertNotIn("Accept-Language", source)
        self.assertIn('M-Bus energy meters', render_page("en-GB"))

    def test_active_diagnostic_battery_display(self):
        page = render_page("en-GB")
        for state in ("normal", "pre-warning", "exhausted", "unknown"):
            self.assertIn(".battery-" + state, page)
        self.assertIn("Battery Status:", page)
        self.assertIn("renderActiveDiagnostics", page)
        self.assertIn("Last verified diagnostics:", page)
        self.assertIn("item.textContent = message", page)

    def test_removed_controls_absent_from_rendered_page(self):
        import inspect
        for language in LANGUAGES:
            page = render_page(language)
            for marker in ('id="auto"', "getElementById('auto')",
                           "Select meter automatically", "Capture frame 5 (test)",
                           "Show capture evidence", "Diagnostic capture:",
                           "Migration completed (24/24 + 23/23)", "captureEvidenceVisible",
                           'id="diagnostic-evidence"'):
                self.assertNotIn(marker, page)
            self.assertIn('id="scan"', page)
            self.assertIn("'/api/select'", page)
            self.assertIn('if (migration === "pending")', page)
            self.assertIn("Meter Installation Status:", page)
            self.assertIn("'/api/migrate'", page.replace('"/api/migrate"', "'/api/migrate'"))
        # UI removal must not remove the existing guarded backend operations.
        source=inspect.getsource(serve)
        self.assertIn('route == "auto"', source)
        self.assertIn('route == "diagnostic_capture"', source)

    def test_compact_diagnostics_and_history_js(self):
        import shutil
        import subprocess
        if not shutil.which("node"):
            self.skipTest("Node required")
        page=render_page("en-GB")
        js=page[page.index("function displayTimestamp"):page.index("function addCell")]
        js+=page[page.index("function renderActiveDiagnostics"):page.index("async function refreshAddressStatus")]
        prelude=r"""
const assert=require('node:assert/strict');
class Element {
  constructor(){this.children=[];this.textContent='';}
  append(...nodes){this.children.push(...nodes);}
  setAttribute(){}
}
const document={createElement:()=>new Element(),createTextNode:s=>s};
const diagnosticOpen=new Map();
"""
        checks=r"""
assert.equal(displayTimestamp('2026-11-27T02:17:30.918239+00:00'),'2026-11-27 02:17:30 UTC');
assert.equal(displayTimestamp('2026-11-27T23:50+01:00'),'2026-11-27 23:50 +01:00');
assert.equal(displayTimestamp('2026-11-22T19:03'),'2026-11-22 19:03');
assert.equal(displayTimestamp(null),'—');
const data={flow_attributes:{wrong_sensor_installation:true,negative_flow:false},installation_attributes:{wrong_sensor_installation:true,negative_flow:null,mounting_side:'return'},read_at_utc:'2026-11-27T02:17:30.918239+00:00'};
const section=renderActiveDiagnostics(data,'meter-a');
const details=section.children.find(x=>x.className==='diagnostic-details');
assert.equal(details.open,false);
assert.equal(details.children.filter(x=>x.textContent.startsWith('wrong sensor installation:')).length,1);
assert.match(details.children.find(x=>x.textContent.startsWith('negative flow:')).textContent,/Flow: Inactive; Installation: Unknown/);
assert.ok(section.children.some(x=>x.className==='diagnostic-warning'&&x.textContent.includes('wrong sensor installation')));
details.open=true;details.ontoggle();
assert.equal(renderActiveDiagnostics(data,'meter-a').children.find(x=>x.className==='diagnostic-details').open,true);
assert.equal(renderActiveDiagnostics(data,'meter-b').children.find(x=>x.className==='diagnostic-details').open,false);
"""
        result=subprocess.run(["node","-"],input=prelude+js+checks,text=True,capture_output=True,timeout=10)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn("Usage (kWh)",page)
        self.assertIn("Reading (kWh)",page)
        self.assertIn('class="help-details"',page)
        self.assertIn('errorDetails.dataset.errorMeter=entry.alias',page)
        self.assertNotIn('migrated.className="migration-status"',page)
        self.assertIn('admin.className="meter-admin"',page)


    def test_experimental_green_accept_and_yellow_block(self):
        import shutil
        import subprocess
        if not shutil.which("node"):
            self.skipTest("Node required")
        page=render_page("en-GB")
        js=page[page.index("const addressFormat ="):page.index("function renderAddressJob")]
        js+=page[page.index("function validAddressInput"):page.index("function updateFastWarning")]
        js+=page[page.index("document.getElementById('address-check').onclick="):page.index("document.getElementById('address-search').onclick=")]
        prelude=r"""
const assert=require('node:assert/strict');
const elements=new Map();
const document={getElementById(id){if(!elements.has(id)) elements.set(id,{value:'2',style:{},checkValidity:()=>true});return elements.get(id);}};
let addressMeter='01234567',addressOld=1,addressChangeEnabled=true,addressChangeBusy=false;
let quarantineRows=[],quarantineRecoveryPending=false,testRequestPending=false;
let addressJob={meter_id:addressMeter,search_id:'test',total:1,status:'completed',results:[{address:2,status:'no_response',observations:['no_response','no_response']}]};
const testPhase=()=> 'off';
const confirm=()=>true;
const calls=[];
const call=async(route,body)=>{calls.push({route,body});return {status:'running'};};
const refresh=async()=>{};
const renderAddressChange=()=>{};
const syncRisk=()=>{};
const addressAction=()=>{throw Error('unexpected search');};
"""
        checks=r"""
(async()=>{
requestEvidenceId='test';requestTarget=2;
syncAddressRequest();
const action=document.getElementById('address-check');
assert.equal(action.textContent,'Accept new address');
assert.equal(action.disabled,false);
addressJob.results[0]={address:2,status:'occupied',observations:['occupied']};
syncAddressRequest();
assert.equal(action.disabled,true);
await action.onclick();
assert.equal(calls.length,0);
addressJob.results[0]={address:2,status:'no_response',observations:['no_response','no_response']};
syncAddressRequest();
await action.onclick();
assert.equal(calls.length,1);
assert.equal(calls[0].route,'/api/address_change');
assert.deepEqual(calls[0].body,{meter_id:'01234567',old_address:1,new_address:2,confirm:true,override:false,accepted_risk:null});
await action.onclick();
assert.equal(calls.length,1);
})().catch(e=>{console.error(e);process.exitCode=1;});
"""
        result=subprocess.run(["node","-"],input=prelude+js+checks,text=True,capture_output=True,timeout=10)
        self.assertEqual(result.returncode,0,result.stderr)


    def test_address_recovery_precedes_startup_verification_only(self):
        from types import SimpleNamespace
        from meter_ui import address_recovery_history_blocked
        with tempfile.TemporaryDirectory() as root:
            marker=Path(root)/"restore.json"
            history=SimpleNamespace(marker=marker,blocked=threading.Event(),startup_pending=True)
            history.blocked.set()
            self.assertFalse(address_recovery_history_blocked(history))
            marker.touch()
            self.assertTrue(address_recovery_history_blocked(history))
            marker.unlink()
            history.startup_pending=False
            self.assertTrue(address_recovery_history_blocked(history))
            history.blocked.clear()
            self.assertFalse(address_recovery_history_blocked(history))


class CommonDiscoveryPresentationTests(unittest.TestCase):
    def test_common_map_precedes_both_instrument_lists(self):
        page = render_page("en-GB")
        self.assertLess(page.index('id="common-results"'), page.index('id="available"'))
        self.assertLess(page.index('id="common-results"'), page.index('id="selected"'))
        self.assertIn("for(let n=0;n<=250;n++)", page)
        self.assertIn("styleCommonMeterHeader(header,item,name===\'selected\')", page)
        self.assertIn("styleAddressChoice(cell,commonChoice(row))", page)
        self.assertIn("if (state.address_change_enabled) {", page)
        self.assertIn("document.getElementById('scan').onclick = ()=>commonAction()", page)

    def test_common_palette_and_javascript_syntax(self):
        import shutil
        import subprocess
        if not shutil.which("node"):
            self.skipTest("Node required")
        for language in LANGUAGES:
            page = render_page(language)
            script = page.split("<script>", 1)[1].split("</script>", 1)[0]
            result = subprocess.run(["node","--check","-"],input=script,
                text=True,capture_output=True,timeout=10)
            self.assertEqual(result.returncode,0,result.stderr)
        page = render_page("en-GB")
        js = page[page.index("function commonChoice("):page.index("function commonRow(")]
        checks = """
const assert=require('node:assert/strict');
assert.equal(commonChoice({status:'occupied',instrument:{}}).bg,'#bfdbfe');
assert.equal(commonChoice({status:'occupied',verified_meter_id:'01234567'}).bg,'#bfdbfe');
assert.equal(commonChoice({status:'occupied'}).bg,'#fef3c7');
assert.equal(commonChoice({status:'occupied_multiple'}).bg,'#fef3c7');
assert.equal(commonChoice({status:'no_response'}).bg,'#dcfce7');
assert.equal(commonChoice({status:'recheck_required'}).bg,'#fee2e2');
assert.equal(commonChoice(undefined).bg,'#f1f5f9');
assert.equal(commonChoice({status:'ambiguous'}).bg,'#fee2e2');
assert.equal(commonChoice({status:'ambiguous',identity_conflict:true}).bg,'#fef3c7');
"""
        result = subprocess.run(["node","-"],input=js+checks,text=True,capture_output=True,timeout=10)
        self.assertEqual(result.returncode,0,result.stderr)

    def test_enabled_outline_independent_of_status_and_registry_refresh(self):
        import shutil
        import subprocess
        if not shutil.which("node"):
            self.skipTest("Node required")
        page=render_page("en-GB")
        js=page[page.index("function markEnabled("):page.index("function commonRow(")]
        checks=r"""
const assert=require('node:assert/strict');
for(const row of [undefined,{status:'occupied',verified_meter_id:'01234567'},
 {status:'no_response'},{status:'occupied_multiple'},{status:'failed'},
 {status:'recheck_required'}]){
  const el={style:{backgroundColor:commonChoice(row).bg},dataset:{}};
  const before=el.style.backgroundColor;
  markEnabled(el,true);
  assert.equal(el.style.border,'3px solid #166534');
  assert.equal(el.dataset.enabled,'true');
  assert.equal(el.style.backgroundColor,before);
  markEnabled(el,false);
  assert.equal(el.style.border,'');
  assert.equal(el.dataset.enabled,'false');
  assert.equal(el.style.backgroundColor,before);
}
"""
        result=subprocess.run(["node","-"],input=js+checks,text=True,capture_output=True,timeout=10)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn("markEnabled(cell,registered.length>0)",page)
        self.assertIn("markEnabled(header,enabled)",page)
        self.assertIn("JSON.stringify([rows,!!historical,Array.from(commonSelected.entries())])",page)
        self.assertIn("updateCommonSelected(state.selected)",page)
        self.assertIn('border:3px solid #166534',page)

    def test_dynamic_common_map_and_header_refresh(self):
        import shutil
        import subprocess
        if not shutil.which("node"):
            self.skipTest("Node required")
        page=render_page("en-GB")
        js=page[page.index("let commonView="):page.index("async function commonAction(")]
        prelude=r"""
const assert=require('node:assert/strict');
class Element {
 constructor(){this.style={};this.dataset={};this.children=[];}
 append(el){this.children.push(el);}
 replaceChildren(){this.children=[];}
 setAttribute(k,v){this[k]=v;}
}
const elements=new Map();
const document={getElementById(id){if(!elements.has(id))elements.set(id,new Element());return elements.get(id);}};
const button=(label,onclick,disabled)=>Object.assign(new Element(),{label,onclick,disabled});
const addressFormat=n=>String(n).padStart(3,'0');
const addressLabels={pending:'Not scanned',occupied:'Occupied',no_response:'No response'};
const styleAddressChoice=(el,c)=>{el.style.backgroundColor=c.bg;el.style.color=c.fg;};
let addressJob=null,lastLists='',addressChangeBusy=false,quarantineRecoveryPending=false,quarantineRows=[];
"""
        checks=r"""
commonEnabled=true;
const grid=()=>document.getElementById('common-results').children;
const header=new Element();
const selected={meter_id:'01234567',address:0};
updateCommonSelected([selected]);
renderCommonDiscovery(null);
assert.equal(grid().length,251);
assert.equal(grid()[0].style.border,'3px solid #166534');
assert.equal(grid()[0].style.backgroundColor,'#f1f5f9');
assert.equal(grid()[1].style.border,'');
assert.equal(document.getElementById('scan').disabled,false);
addressJob={meter_id:null,total:251,status:'running',fast:true,results:[]};
renderCommonDiscovery(addressJob);
assert.equal(document.getElementById('scan').disabled,true);
assert.equal(document.getElementById('common-stop').disabled,false);
for(const [row,color] of [
 [{status:'occupied',verified_meter_id:'01234567'},'#bfdbfe'],
 [{status:'no_response'},'#dcfce7'],
 [{status:'ambiguous'},'#fee2e2'],
 [{status:'ambiguous',identity_conflict:true},'#fef3c7'],
 [{status:'failed'},'#fee2e2'],
 [{status:'no_response',registered_conflict:true},'#fef3c7']]){
 addressJob.results=[{address:0,...row}];
 renderCommonDiscovery(addressJob);
 styleCommonMeterHeader(header,selected,true);
 assert.equal(grid()[0].style.backgroundColor,color);
 assert.equal(header.style.backgroundColor,color);
 assert.equal(header.style.border,'3px solid #166534');
 assert.equal(grid()[0].style.border,'3px solid #166534');
}
addressJob.status='cancelled';addressJob.can_resume=true;
renderCommonDiscovery(addressJob);
assert.equal(document.getElementById('common-resume').disabled,false);
assert.equal(document.getElementById('common-stop').disabled,true);
updateCommonSelected([]);
renderCommonDiscovery(addressJob);
styleCommonMeterHeader(header,selected,false);
assert.equal(grid()[0].style.border,'');
assert.equal(header.style.border,'');
updateCommonSelected([selected,{meter_id:'23456789',address:0}]);
addressJob.status='invalidated';
renderCommonDiscovery(addressJob);
styleCommonMeterHeader(header,selected,true);
assert.equal(grid()[0].style.backgroundColor,'#f1f5f9');
assert.equal(header.style.backgroundColor,'#f1f5f9');
assert.equal(grid()[0].style.border,'3px solid #166534');
assert.match(grid()[0].title,/01234567, 23456789/);
addressJob={status:'idle',total:0,results:[],historical_scan:{completed_at:'2026-01-01T00:00:00Z',fast:true,results:[{address:0,status:'occupied',identified:true},{address:1,status:'no_response'}]}};
renderCommonDiscovery(addressJob);
styleCommonMeterHeader(header,selected,true);
assert.equal(grid()[0].style.backgroundColor,'#bfdbfe');
assert.equal(header.style.backgroundColor,'#bfdbfe');
assert.equal(grid()[0].style.border,'3px solid #166534');
assert.equal(grid()[1].style.backgroundColor,'#dcfce7');
assert.match(document.getElementById('common-progress').textContent,/historical, not live/);
assert.equal(document.getElementById('common-resume').disabled,true);
assert.equal(document.getElementById('common-stop').disabled,true);
addressJob={...addressJob,status:'running',total:251,meter_id:null,results:[]};
renderCommonDiscovery(addressJob);
assert.equal(grid()[0].style.backgroundColor,'#f1f5f9');
"""
        result=subprocess.run(["node","-"],input=prelude+js+checks,text=True,capture_output=True,timeout=10)
        self.assertEqual(result.returncode,0,result.stderr)
