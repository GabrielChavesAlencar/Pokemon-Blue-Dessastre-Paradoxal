# First story visit only. This contract grants no catch, item, ending, or second-DLC flag.
module PaldeaKitakamiVisit
  G=PaldeaExpansionGate
  H=G::H
  A=H::A
  F=H::F
  STATE="paldea.story.teal_mask.first_trip.v1".freeze
  SCHOOL="Paldea: Briar at the Academy [QA]".freeze
  ROAD="Paldea: Briar on Kitakami Road [QA]".freeze
  TO_TOWN="Paldea: Kitakami Road toward Mossui [QA]".freeze
  TO_ROAD="Paldea: Mossui toward Kitakami Road [QA]".freeze
  LOCATIONS={
    invitation:[8031,SCHOOL,[18,13].freeze].freeze,
    briefing:[8064,ROAD,[27,59].freeze].freeze,
    to_town:[8064,TO_TOWN,[41,21].freeze].freeze,
    to_road:[8063,TO_ROAD,[1,30].freeze].freeze,
  }.freeze
  STAGES=[:trip_accepted,:sent_to_mossui].freeze

  def self.place?(where,map,event,id,player)
    mid,label,stance=LOCATIONS.fetch(where)
    map && map.map_id==mid && player && [player.x,player.y]==stance &&
      F.owner?(map,event,id,label)
  end

  def self.phase(global)
    value=A.current_state(global)[STATE]
    raise ArgumentError,"Invalid Kitakami first trip state" unless value.nil? || STAGES.include?(value)
    value
  end

  def self.step(where,global:,map:,event:,id:,player:,present:)
    return :wrong_owner unless [:invitation,:briefing].include?(where) && place?(where,map,event,id,player)
    return :locked unless G.kitakami_story?(global)
    prior=A.current_state(global)
    stage=phase(global)
    if where==:invitation
      return :trip_already_accepted if stage
      target=:trip_accepted
    else
      return :no_trip if stage.nil?
      return :already_briefed if stage==:sent_to_mossui
      target=:sent_to_mossui
    end
    return :busy if @running
    @running=true
    begin
      return :postponed unless present.call(where)==true && A.current_state(global)==prior
      global.instance_variable_set(A::STORE,prior.merge(STATE=>target).freeze)
      :recorded
    ensure
      @running=false
    end
  end

  def self.road?(where,global:,map:,event:,id:,player:)
    [:to_town,:to_road].include?(where) && place?(where,map,event,id,player) &&
      G.kitakami_story?(global) && phase(global)==:sent_to_mossui
  end
  def self.live(id,event)
    {global:$PokemonGlobal,map:$game_map,event:event,id:id,player:$game_player}
  end

  def self.choose_trip?(id,event)
    result=step(:invitation,**live(id,event),present:->(_) {
      pbMessage("Briar: A Academia vai fazer um estudo de campo em Kitakami. Quer viajar comigo agora?",
                ["Viajar","Agora não"],1)==0
    })
    case result
    when :locked
      pbMessage("Briar: Volte depois que o diretor anunciar a Caça ao Tesouro.")
      false
    when :recorded, :trip_already_accepted
      phase($PokemonGlobal)==:trip_accepted
    else
      false
    end
  end

  def self.on_briefing(id,event)
    result=step(:briefing,**live(id,event),present:->(_) {
      pbMessage("Briar: Um dos alunos passou mal na viagem. Vou ficar aqui com ele.")
      pbMessage("Briar: Siga a estrada ao norte até Mossui e avise o responsável pelo Centro Comunitário.")
      true
    })
    pbMessage("Briar: O Centro Comunitário fica em Mossui, ao norte.") if result==:already_briefed
    result
  end

  def self.on_road?(id,event,where)
    road?(where,**live(id,event))
  end
end
