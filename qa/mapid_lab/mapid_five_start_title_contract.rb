def _INTL(text, *args); text; end
def pbMessage(text, opts=nil, _default=0)
  return $choices.shift if opts
  $seen << text
  nil
end

module BlueRegionTravel
  def self.lab_johto_points; [[1002,13,35,2]]; end
  def self.lab_hoenn_points; [[2000,14,15,2]]; end
  def self.sinnoh_points; [[3002,18,18,2]]; end
  def self.installed?; $installed; end
end
module BlueRegionStart
  def self.kanto_integrated?; true; end
  def self.hoenn_integrated?; false; end
  def self.johto_spawn; nil; end
  def self.sinnoh_spawn; nil; end
  def self.request_initial(id); $legacy << id; id == "DECADES" || id == "KANTO"; end
end

def need(value, label)
  raise label unless value
end

$installed = false
$seen = []
$legacy = []
$choices = []
load File.expand_path(ARGV.fetch(0))

need(BlueKantoTitle.start_region_names[2,3] == ["Johto (instalação necessária)", "Hoenn (piloto experimental)", "Sinnoh (instalação necessária)"], "legacy menu changed")
$installed = true
need(BlueKantoTitle.start_region_names[0,5] == ["Decades", "Kanto", "Johto (início direto em preparação)", "Hoenn (início direto em preparação)", "Sinnoh (início direto em preparação)"], "map-only install looked like installed start")
class << BlueKantoTitle
  def launch_hoenn; raise "must never launch legacy Hoenn in the Lab"; end
end
$choices = [2,3,4,11]
need(BlueKantoTitle.choose_start_region == :cancel && $legacy.empty?, "Lab sent player into old installation/unknown spawn")
need($seen.size == 3 && $seen.none? { |msg| msg.include?("ZIP") }, "legacy setup advice survived")

module BlueMapIDLabRegionalStart
  def self.available?(id); {"JOHTO"=>true,"HOENN"=>false,"SINNOH"=>:truthy_wrong}.fetch(id); end
  def self.request_initial(id); $accepted = id; $proof_still_valid; end
end
$proof_still_valid = false
$choices = [2,11]
need(BlueKantoTitle.choose_start_region == :cancel && $accepted == "JOHTO", "stale proof allowed the boot")
$accepted = nil
$proof_still_valid = true
$choices = [3,4,2]
need(BlueKantoTitle.start_region_names[2,3] == ["Johto","Hoenn (início direto em preparação)","Sinnoh (início direto em preparação)"], "labels used nonboolean or missing proof")
need(BlueKantoTitle.choose_start_region == :integrated && $accepted == "JOHTO", "ready provider did not accept selected region")
$choices = [0]
need(BlueKantoTitle.choose_start_region == :decades && $legacy == ["DECADES"], "native Decades start regressed")
$choices = [1]
need(BlueKantoTitle.choose_start_region == :integrated && $legacy == ["DECADES","KANTO"], "native Kanto start regressed")
puts "MAPID_TITLE_ISOLATED_START_PROOF_CONTRACT_OK boot_native=0 title_only=1"
