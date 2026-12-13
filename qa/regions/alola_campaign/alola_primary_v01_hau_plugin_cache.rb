# frozen_string_literal: true
require "zlib"

# Invoked by the guarded GitHub QA runner; stdin/stdout only.
# Game.exe without $DEBUG reads the packed bundle and never recompiles files.
STDIN.binmode
STDOUT.binmode
bundle=Marshal.load(STDIN.read)
plugin="Blue Battle Presentation and Story"
matches=bundle.select { |entry| entry.is_a?(Array) && entry.length==3 && entry[0]==plugin }
raise "expected exactly one packed #{plugin}" unless matches.one?
entries=matches.first.fetch(2)
baseline=File.expand_path(ARGV.fetch(0))
{campaign:"Campaign.rb",story:"Story.rb",journey:"Journey.rb"}.each do |role,name|
  hits=entries.select { |entry| File.basename(entry.fetch(0).tr("\\","/"))==name }
  raise "expected exactly one packed #{name}" unless hits.one?
  entry=hits.first
  bytes=Zlib::Inflate.inflate(entry.fetch(1)).gsub("\r\n","\n")
  source=File.binread(File.join(baseline,name)).gsub("\r\n","\n")
  raise "packed #{name} does not match the pinned baseline source" unless bytes==source
  if role==:journey
    before="  module WildTeams\n    def initialize(*args)\n      if BlueCampaign.active? && (args[4].nil? || Array(args[4]).empty?)\n"
    raise "narrative wild initializer anchor drift" unless bytes.scan(before).one?
    body=before.rstrip+" &&\n          !(defined?(BlueAlolaPrimarySpearow) && BlueAlolaPrimarySpearow.keep_fixed_spearow?(self,args)) &&\n          !(defined?(BlueAlolaV01KukuiTutorial) && BlueAlolaV01KukuiTutorial.keep_fixed?(self,args)) &&\n          !(defined?(BlueAlolaV01Route2Ambush) && BlueAlolaV01Route2Ambush.keep_fixed?(self,args)) &&\n          !(defined?(BlueAlolaV01VerdantFirstDen) && BlueAlolaV01VerdantFirstDen.keep_fixed?(self,args)) &&\n          !(defined?(BlueAlolaV01VerdantSecondDen) && BlueAlolaV01VerdantSecondDen.keep_fixed?(self,args)) &&\n          !(defined?(BlueAlolaV01VerdantFinalDen) && BlueAlolaV01VerdantFinalDen.keep_fixed?(self,args)) &&\n          !(defined?(BlueAlolaV01VerdantTotem) && BlueAlolaV01VerdantTotem.keep_fixed?(self,args)) &&\n          !(defined?(BlueAlolaV01KukuiZDemo) && BlueAlolaV01KukuiZDemo.keep_fixed?(self,args)) &&\n          !(defined?(BlueAlolaV01BrookletTrial) && BlueAlolaV01BrookletTrial.keep_fixed?(self,args)) &&\n          !(defined?(BlueAlolaV01WelaTrial) && BlueAlolaV01WelaTrial.keep_fixed?(self,args)) &&\n          !(defined?(BlueAlolaV01OwnedWild) && BlueAlolaV01OwnedWild.keep_fixed?(self,args))\n"
    patched=bytes.sub(before,body)
    guards=%w[BlueAlolaPrimarySpearow.keep_fixed_spearow? BlueAlolaV01KukuiTutorial.keep_fixed? BlueAlolaV01Route2Ambush.keep_fixed? BlueAlolaV01VerdantFirstDen.keep_fixed? BlueAlolaV01VerdantSecondDen.keep_fixed? BlueAlolaV01VerdantFinalDen.keep_fixed? BlueAlolaV01VerdantTotem.keep_fixed? BlueAlolaV01KukuiZDemo.keep_fixed? BlueAlolaV01BrookletTrial.keep_fixed? BlueAlolaV01WelaTrial.keep_fixed? BlueAlolaV01OwnedWild.keep_fixed?]
    raise "narrative wild guards missing" unless guards.all? { |anchor| patched.scan(anchor).one? }
  else
    patched=AlolaHauScalerSourceProbe.preview(role,bytes)
    raise "guarded #{name} patch was not inserted" unless patched!=bytes &&
      patched.scan("AlolaFirstHauRoster.keep_fixed?").one?
  end
  entry[1]=Zlib::Deflate.deflate(patched)
  warn "ALOLA_PRIMARY_V01_HAU_PACKED_ROSTER_LAYER #{role}"
end
STDOUT.write(Marshal.dump(bundle))
