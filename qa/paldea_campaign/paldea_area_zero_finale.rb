# frozen_string_literal: true
# Only exact in-lab, bound events can run this sequence. A separate composed
# native mounting step supplies these event identities and the battle bridge.
module PaldeaAreaZeroFinale
  G = PaldeaAreaZeroStoryGate
  A = G::A
  MAP = 8056
  ENDING = "paldea.story.base.ending.v1".freeze
  EDITIONS = {
    Scarlet: { professor: :SADA, guardian: :KORAIDON, ability: :ORICHALCUMPULSE,
      team: %i[SLITHERWING SCREAMTAIL BRUTEBONNET FLUTTERMANE SANDYSHOCKS ROARINGMOON].freeze,
      team_ability: :PROTOSYNTHESIS }.freeze,
    Violet: { professor: :TURO, guardian: :MIRAIDON, ability: :HADRONENGINE,
      team: %i[IRONMOTH IRONBUNDLE IRONHANDS IRONJUGULIS IRONTHORNS IRONVALIANT].freeze,
      team_ability: :QUARKDRIVE }.freeze,
  }.freeze

  def self.bind!(actor_rows)
    raise ArgumentError, "Area Zero finale already bound" if @actors
    mapped = {}
    actor_rows.each do |role, id, name, x, y|
      unless [:professor, :protocol, :farewell].include?(role) && !mapped.key?(role) &&
        id.is_a?(Integer) && id > 0 && x.is_a?(Integer) && x >= 0 && y.is_a?(Integer) && y >= 0 &&
        name.is_a?(String) && name.start_with?("Paldea: Zero Lab ")
        raise ArgumentError, "Invalid native finale event"
      end
      if mapped.values.any? { |r| r[0] == id || r[2,2] == [x,y] }
        raise ArgumentError, "Native finale events overlap"
      end
      mapped[role] = [id,name.dup.freeze,x,y].freeze
    end
    raise ArgumentError, "Incomplete native finale" unless mapped.length == 3
    @actors = mapped.freeze
  end

  def self.owned?(role, id, event, subject, player)
    return false unless @actors && subject && subject.map_id == MAP && event && player
    row = @actors[role]
    row && row[0] == id && event.equal?(subject.events[id]) &&
      [event.name,event.x,event.y]==row[1,3] && (event.x-player.x).abs+(event.y-player.y).abs<=1
  end

  def self.opening_edition(global)
    value=PaldeaOpeningCovePath::A.current_state(global)[PaldeaOpeningCove::VERSION]
    return :Scarlet if value=="scarlet"
    return :Violet if value=="violet"
    nil
  end

  def self.professor_team(edition)
    info=EDITIONS.fetch(edition)
    info[:team].each_with_index.map do |species,i|
      [species,i==5 ? 67 : 66,info[:team_ability],nil,nil,nil]
    end
  end

  def self.persist(world, key, value)
    state=A.current_state(world)
    world.instance_variable_set(A::STORE,state.merge(key=>value).freeze)
  end

  # A passed-in native bridge must run an actual TrainerBattle; it returns
  # :won only for a genuine decision and never for a skip/debug path.
  # Protocol battle bridge must use a battle-local Lv68 companion roster
  # instead of swapping the persistent $player.party; do not mount without it.
  def self.activate(world:, role:, id:, event:, subject:, player:, edition:, bridge:)
    return :wrong_event unless owned?(role,id,event,subject,player)
    rules=EDITIONS[edition]
    return :locked unless rules && G.lab_allowed?(world)
    state=A.current_state(world)
    return :finished if state[ENDING]==true
    case role
    when :professor
      before=state[G::AI_CLEARED]
      return :already_won if before==rules[:professor]
      return :conflict if before
      return :retry unless bridge.professor(edition,professor_team(edition))==:won
      persist(world,G::AI_CLEARED,rules[:professor])
      :professor_won
    when :protocol
      return :locked unless G.guardian_allowed?(world,edition)
      before=state[G::PROTOCOL_CLEARED]
      return :already_won if before==rules[:guardian]
      return :conflict if before
      return :retry unless bridge.protocol(edition,rules[:guardian],rules[:ability],72,68)==:won
      persist(world,G::PROTOCOL_CLEARED,rules[:guardian])
      :protocol_won
    when :farewell
      return :locked unless G.credits_allowed?(world,edition)
      # Only the actual finale scene or a verified post-scene arrival callback
      # can return :arrived. A battle result alone cannot release either DLC.
      return :retry unless bridge.farewell(edition)==:arrived
      persist(world,ENDING,true)
      :ended
    else
      :wrong_event
    end
  end
end
