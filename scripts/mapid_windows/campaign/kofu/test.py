import pathlib,json,subprocess,sys,os,zlib,re,hashlib
from server.ruby_marshal import loads
d=pathlib.Path(os.environ["MAPID_WORK"]).resolve(strict=True)/"dot-kofu-windows-static-20261215"
w=d.parent
candidate=w/'dot-windows-campaign-witness-20261215/candidate'
base=candidate if 'mounted' in sys.argv else d/'overlay'
qa=w/'cdee73ff/qa/paldea_campaign'
def get(k):return (base/k).read_bytes()
def run(name,code):
 path=d/(name+'.rb')
 path.write_text(code,encoding='utf8')
 p=subprocess.run([sys.executable,'-B',str(w/'ruby.py'),str(path)],capture_output=True,encoding='utf8',errors='replace')
 (d/(name+'.log')).write_text(p.stdout+p.stderr,encoding='utf8')
 if p.returncode:print(p.stdout[-350:],p.stderr[:980]);sys.exit(1)
 return p.stdout
assert hashlib.sha256((w/'runtime/x64-msvcrt-ruby310.dll').read_bytes()).digest()==hashlib.sha256((candidate/'x64-msvcrt-ruby310.dll').read_bytes()).digest()
plugin=next(t for t in loads(get('Data/PluginScripts.rxdata')) if t[0]==b'Blue Battle Presentation and Story')
region=zlib.decompress(next(t[-1] for t in plugin[2] if t[0]==b'RegionStart.rb'))
assert region.decode('utf8').replace('\r\n','\n')==get('Plugins/ZZZZ Blue Story and Presentation/RegionStart.rb').decode('utf8').replace('\r\n','\n')
main=zlib.decompress(next(t[-1] for t in loads(get('Data/Scripts.rxdata')) if t[1]==b'Main'))
code=get('Data/MapIDKofu.rb').decode('utf8')
pieces=[code.encode(),region,main,get('Data/MapIDRegional.rb')]
for i,raw in enumerate(pieces):
 key=d/f'compile{i}.txt'
 key.write_bytes(raw)
res=run('syntax',"\n".join('RubyVM::InstructionSequence.compile(File.binread('+json.dumps((d/f'compile{i}.txt').as_posix())+').force_encoding("UTF-8"));puts "COMPILED '+x+'"' for i,x in enumerate(['Kofu','RegionStart','Main','MapIDRegional'])))
print(res)
source=(w/'dot-kofu-source-proof-20261215/proof.rb').read_text(encoding='utf8')
head=source[:source.index('# Cascarrafa/Porto')].replace('    def assert_nil','    def assert_empty(x);assert(x.empty?);end\n    def assert_nil')
rows=source[source.index('class TestKofuQuest'):]
rows+= '\n' + (qa/'test_paldea_cascarrafa_kofu.rb').read_text(encoding='utf8').split('class TestCascarrafaKofu')[1].join(['class TestCascarrafaKofu','\n'])
rows+="""
klass=TestCascarrafaKofu
batch=klass.instance_methods(false).grep(/^test_/).sort
batch.each { |m| t=klass.new; t.setup; t.send(m) }
puts "KOFU_GYM_RULES_OK #{batch.size} #{Minitest::Test.total-21}"
"""
sites=[]
for mid in [8006,8007,8034]:
 m=loads(get('Data/Map%d.rxdata'%mid))
 sites.append(str(mid)+'=>'+json.dumps([[i,e.attrs['@name'].decode(),e.attrs['@x'],e.attrs['@y']]for i,e in m.attrs['@events'].items()]))
rows+='MOUNTED={'+','.join(sites)+'}\n'
report=run('static',head+'\n'+code+'\n'+rows+pathlib.Path(__file__).with_name('checks.rb').read_text(encoding='utf8'))
assert 'KOFU_WINDOWS_STATIC_OK' in report and "WINDOWS_KOFU_AUCTION_RULES_OK 2 21" in report
print(report[:95],report.count("PASS "),report[-50:])
