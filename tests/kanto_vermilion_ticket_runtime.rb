# Isolated fixture; exercise only the exact harbor methods from the real source.
# It does not boot Game.exe, import RPG Maker data, edit maps or load saves.
module BlueRegions
  def self.local_achievements(state, region)
    raise "foreign region" unless region == "KANTO"
    state.fetch("badges", [])
  end
end
module BlueRegionTravel
  def self.move_to(target); $moves << target; end
end
module BlueKantoPilot
  def self.kanto_current?; $kanto; end
  def self.progress; $progress; end
  def self.bill_ticket_in_bag?; $bag_ticket; end
  def self.bill_reward; raise "clerk must never grant a ticket"; end
  def self.t(_en, pt); pt; end
  def self.pbMessage(text); $spoken << text; end
  def self.pbFadeOutIn; yield; end
end
source = File.read(ARGV.fetch(0, File.expand_path("../scripts/regions/KantoPilot.rb", __dir__)), encoding: "UTF-8")
start = source.index("  def self.ticketmaster\n")
finish = source.index("  SS_ANNE_RIVAL_KEY", start || 0)
raise "harbor source scope not found" unless start && finish && start < finish
BlueKantoPilot.module_eval(source[start...finish], "KantoPilot harbor source", 1)
def assert(value, description); raise description unless value; end
def scenario(badges: ["CASCADE"], bag: false, permit: false, kanto: true, helped: false)
  $kanto, $bag_ticket = kanto, bag
  $progress = {"badges"=>badges, "pilot_ss_ticket"=>permit, "pilot_bill_helped"=>helped}
  $moves, $spoken = [], []
end
def checked?
  $progress["pilot_ss_anne_ticket_checked"] == true
end
def cross
  BlueKantoPilot.harbor_gate(500, 9, 7)
end
scenario(bag: true)
assert(BlueKantoPilot.ticketmaster && checked?, "real Bag ticket wasn't checked during first conversation")
assert($spoken == ["Marinheiro: conferi seu S.S. Ticket. Embarque liberado!"], "wrong first-clerk dialogue")
assert(cross && $spoken.length == 1 && $moves == [[500,9,7,2]], "verified approach did not warp or repeated dialogue")
scenario(bag: true)
assert(cross && checked? && $spoken.first.include?("conferi seu S.S. Ticket"), "side entry skipped first ticket check")
assert(cross && $spoken.length == 1, "success dialog replayed on second transfer")
assert(!$progress["pilot_ss_ticket"], "floor check created a permanent boarding permit")
$bag_ticket = false
assert(!cross && $moves.length == 2, "receipt alone substituted for a missing ticket")
scenario(badges: [], bag: true)
assert(!cross && !checked? && $moves.empty?, "ticket bypassed Cascade")
scenario
assert(!BlueKantoPilot.ticketmaster && !cross && !checked? && $moves.empty?, "no ticket bypassed check")
scenario(permit: true)
assert(!cross && !checked? && $moves.empty?, "old permit bypassed physical ticket at city gate")
assert(BlueKantoPilot.ss_anne_boarding_allowed?, "interior compatibility changed")
scenario(kanto: false, bag: true)
assert(!BlueKantoPilot.ticketmaster && !cross && !checked? && $spoken.empty? && $moves.empty?, "other region touched")
scenario(helped: true)
assert(!BlueKantoPilot.ticketmaster && !checked?, "failed redemption incorrectly checked")
assert(!$bag_ticket && !$progress["pilot_ss_ticket"], "clerk created a permit or Bag ticket")
assert($spoken.last.include?("S.S. Ticket na Bolsa"), "missing ticket feedback is not explicit")
puts "KANTO_VERMILION_TICKET_CONTRACT_OK"
