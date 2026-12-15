# frozen_string_literal: true
# Award The Way Home only after an owned finale interaction and real arrival
# in Mesagoza. No actor is mounted or credits scheduled merely by loading this.
module PaldeaAreaZeroReturn
  F=PaldeaAreaZeroFinale
  G=PaldeaAreaZeroStoryGate
  A=G::A
  PENDING="paldea.story.area_zero.pending_home.v1".freeze
  TOWN=8002

  def self.bind_arrival!(row)
    raise ArgumentError, "Area Zero arrival already bound" if @arrival
    map,id,label,x,y=row
    raise ArgumentError, "Unexpected Mesagoza landing" unless map==TOWN && id.is_a?(Integer) && id>0 &&
      label=="Paldea: The Way Home arrival [QA]" && [x,y].all? { |n| n.is_a?(Integer) && n>=0 }
    @arrival=[map,id,label.dup.freeze,x,y].freeze
  end

  def self.begin_return(world:, id:, event:, lab:, player:, edition:)
    return :locked unless @arrival && world && F.owned?(:farewell,id,event,lab,player) &&
                          G.credits_allowed?(world,edition)
    state=A.current_state(world)
    return :ended if state[F::ENDING]==true
    pending=[edition.to_s, F::MAP, TOWN, @arrival[3], @arrival[4]].freeze
    before=state[PENDING]
    return :wrong_edition if before && before!=pending
    world.instance_variable_set(A::STORE,state.merge(PENDING=>pending).freeze) unless before
    :ready
  end

  def self.at_home?(map,id,event,player)
    return false unless @arrival && map && player && event
    mid,native_id,label,x,y=@arrival
    map.map_id==mid && id==native_id && event.equal?(map.events[id]) &&
      [event.name,event.x,event.y]==[label,x,y] &&
      (player.x-x).abs+(player.y-y).abs<=1
  end

  def self.finish(world:, id:, event:, map:, player:, edition:, roll_credits:)
    return :wrong_arrival unless world && at_home?(map,id,event,player)
    return :locked unless G.credits_allowed?(world,edition)
    state=A.current_state(world)
    return :ended if state[F::ENDING]==true
    pending=[edition.to_s,F::MAP,TOWN,@arrival[3],@arrival[4]]
    return :locked unless state[PENDING]==pending
    # Playback must return after the native local scene finishes. If loading,
    # playback or returning to the map fails, keep pending and offer retry.
    return :retry unless roll_credits.call(edition)==:complete
    latest=A.current_state(world)
    return :locked unless latest[PENDING]==pending && G.credits_allowed?(world,edition)
    after=latest.dup
    after.delete(PENDING)
    world.instance_variable_set(A::STORE,after.merge(F::ENDING=>true).freeze)
    :ended
  end
end
