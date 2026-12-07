# Compile and probe only the verified staged source; no ready-state injection.
require "digest"

guard, pilot, guard_sha, pilot_sha = ARGV
[[guard, guard_sha], [pilot, pilot_sha]].each do |path, sha|
  raise "source pin mismatch" unless Digest::SHA256.file(path).hexdigest == sha
end
RubyVM::InstructionSequence.compile_file(guard)
RubyVM::InstructionSequence.compile_file(pilot)
load File.expand_path(pilot)
load File.expand_path(guard)

$probe_messages=[]
def _INTL(str); str; end
def pbMessage(str); $probe_messages << str; end
def pbReceiveItem(*); raise "source attempted to grant a reward without a mount"; end
module TrainerBattle
  def self.start(*); raise "source attempted a battle without a mount"; end
end
data=Struct.new(:blue_regions)
["KANTO","JOHTO"].each do |region|
  flags={"ecruteak_visited"=>true}
  $PokemonGlobal=data.new({"version"=>1,"current"=>region,"johto_pilot"=>flags})
  old=Marshal.dump($PokemonGlobal.blue_regions)
  raise "absent target accepted" unless [false,false,false,false]==[
    BlueJohtoEcruteak.dance_theater_rocket,BlueJohtoEcruteak.surf_reward,
    BlueJohtoEcruteak.dance_theater_rocket,BlueJohtoEcruteak.surf_reward]
  raise "state mutated" unless Marshal.dump($PokemonGlobal.blue_regions)==old
end
raise "readiness marker present" if Dir.exist?("Data") || Dir.exist?("PBS") || Dir.exist?("Plugins")
puts "JOHTO_JV29_EXACT_STAGED_GUARD_LOAD_NO_MOUNT_OK denied_requests=8 battle_calls=0 reward_calls=0"
