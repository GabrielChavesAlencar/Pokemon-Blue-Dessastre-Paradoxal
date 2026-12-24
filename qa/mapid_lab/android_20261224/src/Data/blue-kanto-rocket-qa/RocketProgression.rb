# Quarantined source only. No boot hook, title change, map edits or auto-activation.
module BlueKantoRocketHideout
  OUTSIDE=372
  GAME_CORNER=658
  B1F=659
  B2F=660
  B3F=661
  B4F=662
  LIFT=663
  DOOR_TARGETS={1=>[B1F,24,26],2=>[B2F,28,17],4=>[B4F,20,24]}.freeze
  LIFT_ENTRIES={B1F=>[9,1],B2F=>[5,2],B4F=>[6,4]}.freeze
  POSTER_ACTORS=[47,48,52,53].freeze
  B1_BARRIER=[14,16,17,18].freeze

  # No global switch/variable IDs from the Essentials donor. Route flags use
  # actual event IDs only, with the GameData bag receipts kept independent.
  def self.active_owner?(map_id,event_id)
    return false unless defined?(BlueRegionalPolicy) && BlueRegionalPolicy.state&.fetch("current",nil)=="KANTO"
    $game_map && $game_map.map_id==map_id && !!$game_map.events[event_id] && !!$game_self_switches
  end

  def self.done?(map_id,event_id,slot="A")
    $game_self_switches && $game_self_switches[[map_id,event_id,slot]]==true
  end

  def self.mark(map_id,eid,slot="A")
    return false unless active_owner?(map_id,eid)
    $game_self_switches[[map_id,eid,slot]]=true
    $game_map.need_refresh=true
    true
  end

  def self.reveal_stairs
    return false unless active_owner?(GAME_CORNER,51) && done?(GAME_CORNER,54)
    return false unless POSTER_ACTORS.all?{|eid|active_owner?(GAME_CORNER,eid)}
    POSTER_ACTORS.each{|eid|mark(GAME_CORNER,eid)}
    mark(GAME_CORNER,51)
  end

  def self.open_b1_barrier
    return false unless active_owner?(B1F,5) && done?(B1F,5)
    return false unless B1_BARRIER.all?{|eid|active_owner?(B1F,eid)}
    B1_BARRIER.each{|eid|mark(B1F,eid)}
    true
  end

  def self.arm_lift_key
    active_owner?(B4F,1) && done?(B4F,1) && mark(B4F,12)
  end

  def self.b4_guard_pair_defeated?
    done?(B4F,2) && done?(B4F,3)
  end

  def self.can_battle_giovanni?
    active_owner?(B4F,4) && b4_guard_pair_defeated? && !done?(B4F,4)
  end

  # Call only inside the actual TrainerBattle.start victory branch.
  def self.reveal_scope_after_win
    return false unless active_owner?(B4F,4) && active_owner?(B4F,21) && b4_guard_pair_defeated?
    mark(B4F,4) && mark(B4F,21,"B")
  end

  def self.add_key_once(item, holder, mark_slot, prerequisite)
    return false unless active_owner?(B4F,holder) && prerequisite && !done?(B4F,holder,mark_slot)
    return false unless $bag && GameData::Item.exists?(item)
    return false unless $bag.has?(item) || (pbItemBall(item)==true && $bag.has?(item))
    mark(B4F,holder,mark_slot)
  end

  def self.take_lift_key
    add_key_once(:LIFTKEY,12,"B",done?(B4F,1) && done?(B4F,12))
  end

  def self.take_scope
    return false unless defined?(BlueKantoPilot) && BlueKantoPilot.kanto_current?
    progress=BlueKantoPilot.progress
    return false unless progress.is_a?(Hash)
    return false unless add_key_once(:SILPHSCOPE,21,"A",b4_guard_pair_defeated? && done?(B4F,4) && done?(B4F,21,"B"))
    return false unless $bag.has?(:SILPHSCOPE)
    progress["pilot_rocket_hideout_scope"]=true
    true
  end

  # A transient per-session floor, never variables 977/10/11. If none
  # exists after restart, use B1F to leave instead of trapping the player.
  def self.record_lift_entry(map_id,event_id)
    expected=LIFT_ENTRIES[map_id]
    return false unless expected && expected[0]==event_id && active_owner?(map_id,event_id) && $game_temp
    $game_temp.instance_variable_set(:@blue_kanto_rocket_lift_floor,expected[1])
    true
  end

  def self.choose_lift_floor(floor)
    return false unless active_owner?(LIFT,2) && DOOR_TARGETS.key?(floor) && $game_temp
    return false unless $bag && $bag.has?(:LIFTKEY)
    $game_temp.instance_variable_set(:@blue_kanto_rocket_lift_floor,floor)
    true
  end

  def self.lift_exit
    return nil unless active_owner?(LIFT,1) && $game_temp
    floor=$game_temp.instance_variable_get(:@blue_kanto_rocket_lift_floor)
    DOOR_TARGETS.fetch(floor,DOOR_TARGETS.fetch(1)).dup
  end
end
