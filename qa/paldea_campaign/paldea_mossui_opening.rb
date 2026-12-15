# The first Carmine battle is a story encounter: both a completed win and a loss continue.
# It never writes the Teal Mask ending or unlocks Blueberry.
module PaldeaMossuiOpening
  V=PaldeaKitakamiVisit
  G=V::G
  A=V::A
  F=V::F
  STATE="paldea.story.teal_mask.first_carmine.v1".freeze
  MAP=8063
  CARMINE="Paldea: Carmine at the Mossui Community Center [QA]".freeze
  STANCE=[15,16].freeze
  ROSTERS={
    before:[
      [:POOCHYENA,12,:RUNAWAY,[:BITE,:TACKLE,:HOWL].freeze].freeze,
      [:VULPIX,12,:FLASHFIRE,[:EMBER,:DISABLE,:QUICKATTACK,:SPITE].freeze].freeze,
      [:POLTCHAGEIST,13,:HOSPITALITY,[:MEGADRAIN,:ASTONISH,:WITHDRAW].freeze].freeze,
    ].freeze,
    after:[
      [:POOCHYENA,60,:RUNAWAY,[:CRUNCH,:HOWL,:TAKEDOWN,:FIREFANG].freeze].freeze,
      [:VULPIX,60,:FLASHFIRE,[:FLAMETHROWER,:EXTRASENSORY,:WILLOWISP,:DISABLE].freeze].freeze,
      [:POLTCHAGEIST,60,:HOSPITALITY,[:GIGADRAIN,:SHADOWBALL,:FOULPLAY,:STUNSPORE].freeze].freeze,
    ].freeze,
  }.freeze
  REWARDS={before:728,after:3360}.freeze
  OUTCOMES=[:won,:lost].freeze

  def self.profile(global)
    variant=G.base_ending?(global) ? :after : :before
    [variant,ROSTERS.fetch(variant),REWARDS.fetch(variant)]
  end

  def self.outcome(global)
    value=A.current_state(global)[STATE]
    raise ArgumentError,"Invalid Carmine story result" unless value.nil? || OUTCOMES.include?(value)
    value
  end

  def self.eligible?(global)
    G.kitakami_story?(global) && V.phase(global)==:sent_to_mossui
  end

  def self.center_access?(global)
    eligible?(global) && OUTCOMES.include?(outcome(global))
  end

  def self.challenge(global:,map:,event:,id:,player:,battle:)
    return :wrong_owner unless map && map.map_id==MAP && player &&
                              [player.x,player.y]==STANCE && F.owner?(map,event,id,CARMINE)
    return :locked unless eligible?(global)
    return :already_done if outcome(global)
    return :busy if @running
    prior=A.current_state(global)
    mode,party,reward=profile(global)
    @running=true
    begin
      result=battle.call(mode,party)
      status={1=>:won,2=>:lost}[result]
      return :not_completed unless status && A.current_state(global)==prior
      global.instance_variable_set(A::STORE,prior.merge(STATE=>status).freeze)
      [status,status==:won ? reward : 0].freeze
    ensure
      @running=false
    end
  end
end
