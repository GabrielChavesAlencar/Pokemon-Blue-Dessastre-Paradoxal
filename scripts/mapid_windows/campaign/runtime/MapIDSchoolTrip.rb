module PaldeaExpansionGate
  H=PaldeaTreasureHunt
  A=H::A
  BASE_ENDING="paldea.story.base.ending.v1".freeze
  TEAL_MASK_ENDING="paldea.story.teal_mask.ending.v1".freeze
  BLUEBERRY_ENDING="paldea.story.indigo_disk.ending.v1".freeze

  def self.kitakami_story?(global)
    H.announced?(global)
  end

  def self.base_ending?(global)
    H.announced?(global) && A.current_state(global)[BASE_ENDING]==true
  end

  def self.kitakami_ending?(global)
    kitakami_story?(global) && A.current_state(global)[TEAL_MASK_ENDING]==true
  end

  def self.blueberry_story?(global)
    base_ending?(global) && kitakami_ending?(global)
  end

  def self.blueberry_ending?(global)
    blueberry_story?(global) && A.current_state(global)[BLUEBERRY_ENDING]==true
  end
end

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

# Battle/runtime adapter: only the approved Mossui events may invoke it.
module PaldeaMossuiRuntime
  M=PaldeaMossuiOpening
  V=M::V
  F=M::F
  TYPE=:PALDEA_QA_CARMINE
  IDENTITY="PaldeaMossuiCarmineQA".freeze
  DOORS={
    enter:[[15,16],"Paldea: Mossui Community Center entrance [QA]"],
    leave:[[46,17],"Paldea: Mossui Community Center exit [QA]"],
    caretaker:[[44,10],"Paldea: Mossui Community Center caretaker [QA]"],
  }.freeze

  def self.battle(_profile,roster,version:0,prompt:nil)
    return nil if BattleCreationHelperMethods.skip_battle? || !$game_temp.battle_rules.empty?
    type=GameData::TrainerType.try_get(TYPE)
    if type
      return nil unless type.flags.include?(IDENTITY)
    else
      return nil unless pbResolveBitmap("Graphics/Trainers/#{TYPE}") &&
                         pbResolveBitmap("Graphics/Characters/trainer_#{TYPE}")
      GameData::TrainerType.register({id:TYPE,real_name:"Treinadora Pokémon",gender:1,
                                     base_money:56,skill_level:50,flags:[IDENTITY]})
    end
    party=roster.map do |species,level,ability,moves,item|
      return nil unless GameData::Species.exists?(species) && GameData::Ability.exists?(ability) &&
                        moves.all? { |move| GameData::Move.exists?(move) } && (!item || GameData::Item.exists?(item))
      mon={species:species,level:level,moves:moves.dup,no_tera:true}
      mon[:gender]=1 unless [:POLTCHAGEIST,:SINISTCHA].include?(species)
      mon[:item]=item if item
      mon
    end
    handler=GameData::Trainer.new({id:[TYPE,"Carmine",version],trainer_type:TYPE,real_name:"Carmine",
                                  version:version,items:[],pokemon:party}).to_trainer
    return nil unless handler.party.length==roster.length
    handler.party.zip(roster).each do |mon,(_,_,ability,_,item)|
      mon.ability=ability
      return nil unless mon.ability_id==ability && (!item || mon.item_id==item)
    end
    pbMessage(prompt || "Carmine: Então vocês são da Academia de Paldea? Quero ver como você batalha.")
    begin
      %w[single canLose cannotRun noPartner noMoney].each { |rule| setBattleRule(rule) }
      setBattleRule("outcomeVar",0)
      TrainerBattle.start_core(handler)
    ensure
      $game_temp.clear_battle_rules
    end
  end

  def self.on_carmine(id,event)
    before=M::A.current_state($PokemonGlobal)
    money_before=$player.money
    result=M.challenge(**V.live(id,event),battle:method(:battle))
    return result unless result.is_a?(Array)
    verdict,reward=result
    begin
      $player.money=money_before+reward
    rescue StandardError
      $PokemonGlobal.instance_variable_set(M::A::STORE,before)
      raise
    end
    if verdict==:lost && $player.party.none? { |p| p.able? }
      $player.heal_party
    end
    pbMessage("Kieran: O Centro Comunitário fica logo ali. Podemos avisar o responsável pela viagem.")
    result
  end

  def self.door?(id,event,which)
    stance,label=DOORS.fetch(which)
    return false unless $game_map&.map_id==M::MAP && F.owner?($game_map,event,id,label) &&
                        [$game_player.x,$game_player.y]==stance && M.center_access?($PokemonGlobal)
    true
  end

  def self.on_kieran(id,event)
    return unless M.eligible?($PokemonGlobal) && $game_map&.map_id==M::MAP &&
                  F.owner?($game_map,event,id,"Paldea: Kieran at the Mossui Community Center [QA]")
    if M.center_access?($PokemonGlobal)
      pbMessage("Kieran: O responsável pela viagem está no Centro Comunitário.")
    else
      pbMessage("Kieran: A Carmine quer falar com você.")
    end
  end

  def self.on_caretaker(id,event)
    return unless door?(id,event,:caretaker)
    pbMessage("Responsável: Bem-vindos a Mossui! Obrigado por avisar sobre o grupo da Briar.")
  end
end

# Physical Community Center milestone; does not complete the expansion.
module PaldeaMossuiStudy
  M=PaldeaMossuiOpening
  R=PaldeaMossuiRuntime
  V=M::V
  A=M::A
  STATE="paldea.story.teal_mask.mossui_study.v1".freeze
  ITEM=:PALDEA_ROTOSTICK
  ITEM_FLAG="BluePaldeaMossuiStudy".freeze
  STAGES=[:checked_in,:rested,:briefed].freeze
  WELCOME="Responsável: Bem-vindos a Mossui! Obrigado por avisar sobre o grupo da Briar.".freeze
  REST="Responsável: A excursão começa pela manhã. Quer descansar agora?".freeze
  BACK="Briar: Quer voltar ao saguão da Academia de Paldea?".freeze
  REVISIT="Briar: Quer voltar à estrada de Kitakami?".freeze

  def self.phase(global)
    value=A.current_state(global)[STATE]
    raise ArgumentError,"Invalid Mossui study state" unless value.nil? || STAGES.include?(value)
    value
  end

  def self.owner?(map,event,id,character)
    map && map.map_id==M::MAP && character && [character.x,character.y]==R::DOORS.fetch(:caretaker).first &&
      V::F.owner?(map,event,id,R::DOORS.fetch(:caretaker).last)
  end

  def self.register_item
    stock=GameData::Item.try_get(:ROTOMCATALOG) || GameData::Item.try_get(:TOWNMAP)
    return false unless stock && stock.is_key_item?
    item=GameData::Item.try_get(ITEM)
    unless item
      GameData::Item.register(id:ITEM,real_name:"Roto-Stick",real_name_plural:"Roto-Sticks",price:0,
        pocket:stock.pocket,consumable:false,show_quantity:false,real_description:"Acessório de campo usado nas fotos das placas de Kitakami.",
        flags:["KeyItem",ITEM_FLAG])
      item=GameData::Item.try_get(ITEM)
    end
    item && item.is_key_item? && item.pocket==stock.pocket && item.flags.include?(ITEM_FLAG)
  end

  def self.progress(global:,map:,event:,id:,character:,healer:,bag:,present:,still_here:,item_available:)
    return :wrong_owner unless owner?(map,event,id,character) && still_here.call
    return :locked unless M.center_access?(global)
    previous=phase(global)
    return :complete if previous==:briefed
    return :busy if @running
    prior=A.current_state(global)
    @running=true
    begin
      target={nil=>:checked_in,checked_in: :rested,rested: :briefed}.fetch(previous)
      return :bag_unavailable if target==:briefed && (!bag || !item_available.call)
      return :party_unavailable if target==:rested && (!healer || healer.party.empty?)
      return :declined unless present.call(target)==true
      return :wrong_owner unless still_here.call && owner?(map,event,id,character) && A.current_state(global)==prior
      healer.heal_party if target==:rested
      if target==:briefed && !bag.has?(ITEM)
        return :bag_unavailable unless bag.add(ITEM)
      end
      global.instance_variable_set(A::STORE,prior.merge(STATE=>target).freeze)
      target
    ensure
      @running=false
    end
  end

  def self.study_ready?(global,bag)
    M.center_access?(global) && phase(global)==:briefed && bag && bag.has?(ITEM)
  end

  def self.caretaker(id,event)
    if defined?(PaldeaKitakamiEnding) && PaldeaKitakamiEnding.state($PokemonGlobal)[:step]==:farewell
      return PaldeaKitakamiEnding.on_actor(id,event,:farewell)
    end
    if defined?(PaldeaKitakamiFinalSign) && PaldeaKitakamiFinalSign.phase($PokemonGlobal)==:photo
      return PaldeaKitakamiFinalSign.story(id,event,:rest)
    end
    map,character=$game_map,$game_player
    result=progress(global:$PokemonGlobal,map:map,event:event,id:id,character:character,healer:$player,
      bag:$bag,still_here:-> { $game_map.equal?(map) && $game_player.equal?(character) &&
        !$game_temp.in_battle && !$game_temp.player_transferring },item_available:method(:register_item),
      present:->(step) {
        case step
        when :checked_in
          pbMessage(WELCOME)
          pbMessage("Responsável: Fique no Centro esta noite. Amanhã começa o trabalho de campo.")
          true
        when :rested
          pbConfirmMessage(REST)
        when :briefed
          true
        end
      })
    case result
    when :rested
      pbMessage("De manhã, sua equipe está recuperada. Fale com o responsável para começar a excursão.")
    when :briefed
      pbMessage("Você recebeu o Roto-Stick!")
      pbMessage("Responsável: A atividade é registrar as três placas da história de Kitakami em fotos.")
    when :bag_unavailable
      pbMessage("Não foi possível guardar o Roto-Stick. Fale comigo de novo depois.")
    when :complete
      pbMessage("Responsável: Use o Roto-Stick nas placas. Briar pode ajudar se quiser voltar a Paldea.")
    end
    result
  end

  def self.confirm_transfer(which,global:,map:,event:,id:,player:,bag:,choose:,still_here:)
    where={home: :briefing,road: :invitation}[which]
    return false unless where && V.place?(where,map,event,id,player) && still_here.call && study_ready?(global,bag)
    prior=A.current_state(global)
    line=which==:home ? BACK : REVISIT
    choose.call(line)==true && still_here.call && V.place?(where,map,event,id,player) &&
      A.current_state(global)==prior && study_ready?(global,bag)
  end

  def self.transfer?(id,event,which)
    here=$game_map
    confirm_transfer(which,**V.live(id,event),bag:$bag,choose:->(line) { pbConfirmMessage(line) },
      still_here:-> { $game_map.equal?(here) && !$game_temp.in_battle && !$game_temp.player_transferring })
  end

  def self.school_trip?(id,event)
    if V.phase($PokemonGlobal)==:sent_to_mossui
      return transfer?(id,event,:road)
    end
    V.choose_trip?(id,event)
  end

  def self.road_return?(id,event)
    return transfer?(id,event,:home) if study_ready?($PokemonGlobal,$bag)
    V.on_briefing(id,event)
    false
  end
end

PaldeaMossuiStudy.register_item if defined?(GameData::Item)

# Provincial travel follows the public roads only after the Academy briefing.

BLUE_PALDEA_KITAKAMI_SIGNS={mossui_reveler:[8063,[25,16].freeze,"Paldea: Mossui bridge toward Reveler's Road [QA]".freeze].freeze,
reveler_mossui:[8074,[10,44].freeze,"Paldea: Reveler's Road bridge toward Mossui [QA]".freeze].freeze,
reveler_hall:[8074,[31,18].freeze,"Paldea: Reveler's Road path toward Kitakami Hall [QA]".freeze].freeze,
hall_reveler:[8073,[13,23].freeze,"Paldea: Kitakami Hall path toward Reveler's Road [QA]".freeze].freeze,
hall_sign:[8073,[7,9].freeze,"Paldea: Second sign: Kitakami Hall [QA]".freeze].freeze,
kieran:[8063,[16,18].freeze,"Paldea: Kieran at the Mossui Community Center [QA]".freeze].freeze,
mossui_apple:[8063,[2,12].freeze,"Paldea: Mossui path toward Apple Hills [QA]".freeze].freeze,
apple_mossui:[8065,[44,14].freeze,"Paldea: Apple Hills path toward Mossui [QA]".freeze].freeze,
apple_plaza:[8065,[22,11].freeze,"Paldea: Apple Hills path toward Loyalty Plaza [QA]".freeze].freeze,
plaza_apple:[8075,[14,11].freeze,"Paldea: Loyalty Plaza path toward Apple Hills [QA]".freeze].freeze,
loyalty_sign:[8075,[13,9].freeze,"Paldea: First sign: Loyalty Plaza [QA]".freeze].freeze}.freeze
# Port of the field study at 22d48a9d. Only the western route is mounted.
module PaldeaKitakamiSigns
  S=PaldeaMossuiStudy
  M=S::M
  G=M::G
  A=M::A
  F=M::F
  DUEL="paldea.story.teal_mask.mossui_kieran.v1".freeze
  PHOTOS="paldea.story.teal_mask.signboards.v1".freeze
  TRAINER=:PALDEA_QA_KIERAN
  OWNER="BluePaldeaMossuiKieran".freeze
  TEAM={
    before:[
      [:SENTRET,12,:RUNAWAY,[:SCRATCH,:DEFENSECURL,:QUICKATTACK].freeze].freeze,
      [:YANMA,12,:COMPOUNDEYES,[:QUICKATTACK,:AIRCUTTER,:SWIFT,:STRUGGLEBUG].freeze].freeze,
    ].freeze,
    after:[
      [:SENTRET,59,:FRISK,[:QUICKATTACK,:TAKEDOWN,:AMNESIA,:DIG].freeze].freeze,
      [:YANMA,60,:COMPOUNDEYES,[:BUGBUZZ,:AIRCUTTER,:QUICKATTACK,:GIGADRAIN].freeze].freeze,
    ].freeze,
  }.freeze
  CASH={before:528,after:2640}.freeze
  WIN_LOSS=[:won,:lost].freeze
  ORDER=[:loyalty_sign,:hall_sign].freeze
  WEST=[:mossui_apple,:apple_mossui,:apple_plaza,:plaza_apple].freeze
  EAST=[:mossui_reveler,:reveler_mossui,:reveler_hall,:hall_reveler].freeze
  LINES={
    loyalty_sign:"A placa conta que os Três Leais protegeram a vila. Kieran diz que sempre quis saber mais sobre o ogro.",
    hall_sign:"A placa fala das máscaras do ogro. Kieran quer investigar a lenda antes de visitar a última placa.",
  }.freeze

  def self.place?(stage,map,event,id,hero)
    expected=BLUE_PALDEA_KITAKAMI_SIGNS[stage]
    return false unless expected && map && hero
    mid,xy,label=expected
    map.map_id==mid && [hero.x,hero.y]==xy && F.owner?(map,event,id,label)
  end

  def self.duel?(global); WIN_LOSS.include?(A.current_state(global)[DUEL]); end

  def self.photos(global)
    value=A.current_state(global).fetch(PHOTOS,[])
    raise ArgumentError,"Invalid Kitakami fieldwork record" unless [[],ORDER.first(1),ORDER].include?(value)
    value
  end

  def self.challenge(global:,map:,event:,id:,hero:,player:,bag:,battle:)
    return :wrong_owner unless place?(:kieran,map,event,id,hero)
    return :locked unless S.study_ready?(global,bag)
    return :already_done if duel?(global)
    return :busy if @running
    before,cash=A.current_state(global),player.money
    profile=G.base_ending?(global) ? :after : :before
    @running=true
    begin
      result=battle.call(profile,TEAM.fetch(profile))
      status={1=>:won,2=>:lost}[result]
      return :unfinished unless status && A.current_state(global)==before
      begin
        player.money=cash+CASH.fetch(profile) if status==:won
        global.instance_variable_set(A::STORE,before.merge(DUEL=>status).freeze)
      rescue StandardError
        player.money=cash if status==:won
        return :unfinished
      end
      player.heal_party if status==:lost && player.party.none? { |mon| mon.able? }
      status
    ensure
      @running=false
    end
  end

  def self.transfer?(stage,global:,map:,event:,id:,hero:,bag:)
    return false unless (WEST+EAST).include?(stage) && place?(stage,map,event,id,hero)
    return false unless S.study_ready?(global,bag) && duel?(global)
    return true if WEST.include?(stage)
    photos(global).include?(:loyalty_sign)
  end

  def self.photo(stage,global:,map:,event:,id:,hero:,bag:,capture:,still_here:)
    return :wrong_owner unless ORDER.include?(stage) && place?(stage,map,event,id,hero) && still_here.call
    return :locked unless S.study_ready?(global,bag) && duel?(global)
    old=photos(global)
    return :already_done if old.include?(stage)
    return :out_of_order unless ORDER[old.length]==stage
    before=A.current_state(global)
    return :declined unless capture.call(LINES.fetch(stage))==true
    return :wrong_owner unless still_here.call && place?(stage,map,event,id,hero) && A.current_state(global)==before
    global.instance_variable_set(A::STORE,before.merge(PHOTOS=>(old+[stage]).freeze).freeze)
    :recorded
  end

  def self.trainer_battle(_profile,roster,version:0,prompt:nil)
    return nil if BattleCreationHelperMethods.skip_battle? || !$game_temp.battle_rules.empty?
    kind=GameData::TrainerType.try_get(TRAINER)
    return nil if kind && !kind.flags.include?(OWNER)
    if !kind
      return nil unless pbResolveBitmap("Graphics/Trainers/#{TRAINER}") && pbResolveBitmap("Graphics/Characters/PaldeaQAKieran")
      GameData::TrainerType.register(id:TRAINER,real_name:"Treinador Pokémon",gender:0,
                                     base_money:44,skill_level:50,flags:[OWNER])
    end
    party=roster.map do |species,level,ability,moves,item|
      return nil unless GameData::Species.exists?(species) && GameData::Ability.exists?(ability) &&
                        moves.all? { |move| GameData::Move.exists?(move) } && (!item || GameData::Item.exists?(item))
      spec={species:species,level:level,gender:0,moves:moves.dup,no_tera:true}
      spec[:item]=item if item
      spec
    end
    trainer=GameData::Trainer.new(id:[TRAINER,"Kieran",version],trainer_type:TRAINER,real_name:"Kieran",version:version,
                                  items:[],pokemon:party).to_trainer
    return nil unless trainer.party.length==roster.length
    trainer.party.zip(roster).each do |mon,(species,level,ability,_moves,item)|
      return nil unless mon.species==species && mon.level==level
      mon.ability=ability
      return nil unless mon.ability_id==ability && (!item || mon.item_id==item)
    end
    pbMessage(prompt || "Kieran: Podemos batalhar antes de sair? Depois encontramos a primeira placa perto dos pomares.")
    begin
      %w[single canLose cannotRun noPartner noMoney].each { |rule| setBattleRule(rule) }
      setBattleRule("outcomeVar",0)
      TrainerBattle.start_core(trainer)
    ensure
      $game_temp.clear_battle_rules
    end
  end

  def self.live(id,event)
    {global:$PokemonGlobal,map:$game_map,event:event,id:id,hero:$game_player,bag:$bag}
  end

  def self.on_kieran(id,event)
    if defined?(PaldeaKitakamiFinalSign) && PaldeaKitakamiFinalSign.ready?($PokemonGlobal,$bag) &&
       PaldeaKitakamiFinalSign.phase($PokemonGlobal).nil?
      return PaldeaKitakamiFinalSign.story(id,event,:hint)
    end
    if !S.study_ready?($PokemonGlobal,$bag)
      return PaldeaMossuiRuntime.on_kieran(id,event)
    end
    result=challenge(**live(id,event),player:$player,battle:method(:trainer_battle))
    if WIN_LOSS.include?(result) || result==:already_done
      pbMessage("Kieran: Vamos passar por Apple Hills até Loyalty Plaza. É lá que fica a primeira placa.")
    end
    result
  end

  def self.on_transfer?(id,event,which)
    transfer?(which,**live(id,event))
  end

  def self.on_sign(id,event,which)
    current=$game_map
    result=photo(which,**live(id,event),capture:->(line) {
      pbMessage(line)
      pbConfirmMessage("Registrar esta placa com o Roto-Stick?")
    },still_here:-> { $game_map.equal?(current) && !$game_temp.in_battle && !$game_temp.player_transferring })
    pbMessage("Foto registrada na atividade de campo.") if result==:recorded
    pbMessage("Esta placa já foi registrada.") if result==:already_done
    result
  end
end

BLUE_PALDEA_KITAKAMI_DEN={
from_den:[8078,[10, 13].freeze,"Paldea: Dreaded Den exit [QA]".freeze].freeze,
kieran:[8076,[97, 49].freeze,"Paldea: Kieran at the Dreaded Den approach [QA]".freeze].freeze,
survey:[8078,[10, 9].freeze,"Paldea: Search the Dreaded Den [QA]".freeze].freeze,
to_den:[8076,[95, 49].freeze,"Paldea: Dreaded Den cave mouth [QA]".freeze].freeze,
to_hall:[8076,[105, 73].freeze,"Paldea: Oni Mountain return to Kitakami Hall [QA]".freeze].freeze,
to_mountain:[8073,[1, 3].freeze,"Paldea: Hall trail to Oni Mountain [QA]".freeze].freeze
}.freeze
# Hall approach, Kieran's rematch and investigation of the Dreaded Den.
module PaldeaKitakamiDen
  S=PaldeaKitakamiSigns
  A=S::A
  G=S::G
  F=S::F
  WIN="paldea.story.teal_mask.dreaded_den.kieran.v1".freeze
  VISIT="paldea.story.teal_mask.dreaded_den.visited.v1".freeze
  CASH={before:704,after:2904}.freeze
  TEAM={
    before:[
      [:POLIWAG,15,:WATERABSORB,[:WATERGUN,:POUND,:HAZE,:MUDSHOT].freeze].freeze,
      [:YANMA,16,:COMPOUNDEYES,[:QUICKATTACK,:AIRCUTTER,:SWIFT,:STRUGGLEBUG].freeze].freeze,
      [:FURRET,16,:RUNAWAY,[:DIG,:QUICKATTACK,:DEFENSECURL,:FURYSWIPES].freeze].freeze,
    ].freeze,
    after:[
      [:FURRET,62,:FRISK,[:QUICKATTACK,:DOUBLEEDGE,:AMNESIA,:DIG].freeze].freeze,
      [:YANMA,62,:COMPOUNDEYES,[:BUGBUZZ,:AIRCUTTER,:GIGADRAIN,:QUICKATTACK].freeze].freeze,
      [:POLIWHIRL,66,:WATERABSORB,[:LIQUIDATION,:HAZE,:TAKEDOWN,:BELLYDRUM].freeze].freeze,
    ].freeze,
  }.freeze

  def self.place?(kind,map,event,id,hero)
    row=BLUE_PALDEA_KITAKAMI_DEN[kind]
    return false unless row && map && hero
    mid,xy,label=row
    map.map_id==mid && [hero.x,hero.y]==xy && F.owner?(map,event,id,label)
  end

  def self.ready?(global,bag)
    S::S.study_ready?(global,bag) && S.duel?(global) && S.photos(global)==S::ORDER
  end

  def self.on_pass?(id,event,kind)
    global=$PokemonGlobal
    return false unless place?(kind,$game_map,event,id,$game_player) &&
                        !$game_temp.in_battle && !$game_temp.player_transferring
    case kind
    when :to_mountain then ready?(global,$bag)
    when :to_den then ready?(global,$bag) && A.current_state(global)[WIN]==true
    when :to_hall,:from_den then true
    else false
    end
  end

  def self.challenge(global:,map:,event:,id:,hero:,player:,bag:,still_here:,battle:)
    return :wrong_owner unless place?(:kieran,map,event,id,hero) && still_here.call
    return :locked unless ready?(global,bag)
    before=A.current_state(global)
    return :already_done if before[WIN]==true
    return :busy if @engaged
    return :need_pokemon unless player && player.party.any? { |mon| mon.able? }
    profile=G.base_ending?(global) ? :after : :before
    money=player.money
    @engaged=true
    begin
      result=battle.call(profile,TEAM.fetch(profile))
      return :unfinished unless [1,2].include?(result) && before==A.current_state(global) &&
                                still_here.call && place?(:kieran,map,event,id,hero)
      if result==2
        player.heal_party if player.party.none? { |mon| mon.able? }
        return :lost
      end
      begin
        player.money=money+CASH.fetch(profile)
        global.instance_variable_set(A::STORE,before.merge(WIN=>true).freeze)
      rescue StandardError
        player.money=money
        return :unfinished
      end
      :won
    ensure
      @engaged=false
    end
  end

  def self.search(global:,map:,event:,id:,hero:,bag:,still_here:,present:)
    return :wrong_owner unless place?(:survey,map,event,id,hero) && still_here.call
    before=A.current_state(global)
    return :locked unless ready?(global,bag) && before[WIN]==true
    return :already_done if before[VISIT]==true
    return :declined unless present.call==true
    return :wrong_owner unless still_here.call && place?(:survey,map,event,id,hero) && before==A.current_state(global)
    global.instance_variable_set(A::STORE,before.merge(VISIT=>true).freeze)
    :recorded
  end

  def self.live(id,event)
    map=$game_map
    {global:$PokemonGlobal,map:map,id:id,event:event,hero:$game_player,bag:$bag,
     still_here:-> { $game_map.equal?(map) && !$game_temp.in_battle && !$game_temp.player_transferring }}
  end

  def self.on_kieran(id,event)
    res=challenge(**live(id,event),player:$player,battle:-> (profile,roster) {
      S.trainer_battle(profile,roster,version:1,
        prompt:"Kieran: E se a nossa batalha chamar a atenção do ogro? Vamos tentar antes de entrar.")
    })
    pbMessage("Kieran: Vamos olhar lá dentro.") if [:won,:already_done].include?(res)
    pbMessage("Kieran: Vou esperar aqui. Podemos tentar de novo quando você estiver pronto.") if res==:lost
    res
  end

  def self.on_survey(id,event)
    search(**live(id,event),present:-> {
      pbMessage("A gruta está vazia. Kieran sugere voltar ao salão para o Festival das Máscaras.")
      true
    })
  end
end

BLUE_PALDEA_KITAKAMI_FESTIVAL={
family:[8063,[4, 8].freeze,"Paldea: Kitakami mask maker at the northwestern home [QA]".freeze].freeze,
carmine:[8063,[3, 10].freeze,"Paldea: Carmine outside her Mossui home [QA]".freeze].freeze,
booth:[8073,[9, 12].freeze,"Paldea: Ogre Oustin fruit basket [QA]".freeze].freeze,
red:[8073,[10, 11].freeze,"Paldea: Ogre Oustin red balloon [QA]".freeze].freeze,
green:[8073,[13, 11].freeze,"Paldea: Ogre Oustin green balloon [QA]".freeze].freeze,
blue:[8073,[10, 14].freeze,"Paldea: Ogre Oustin blue balloon [QA]".freeze].freeze,
orange:[8073,[13, 12].freeze,"Paldea: Ogre Oustin orange balloon [QA]".freeze].freeze,
ogerpon:[8073,[12, 19].freeze,"Paldea: Masked figure by the festival stairs [QA]".freeze].freeze
}.freeze
# The Festival of Masks: prepare in Mossui, battle Carmine, play the physical festival
# minigame, recover Ogerpon's mask and show it to the mask maker.
module PaldeaKitakamiFestival
  D=PaldeaKitakamiDen
  A=D::A
  F=D::F
  STATE="paldea.story.teal_mask.festival.v1".freeze
  STEPS=[:none,:prepared,:duel_won,:game_won,:mask_found,:grandpa].freeze
  STYLE=:PALDEA_TEAL_STYLE_CARD
  BROKEN=:PALDEA_BROKEN_TEAL_MASK
  OWNER="PaldeaFestivalPhysical".freeze
  # 2D local adaptation: four fixed balloon sources and one basket.
  COLORS=[:red,:green,:blue,:orange].freeze
  LIMIT=70
  TEAM={
    before:[
      [:MORPEKO,16,:HUNGERSWITCH,[:THUNDERSHOCK,:POWERTRIP,:BITE,:LEER].freeze,nil].freeze,
      [:SWADLOON,16,:LEAFGUARD,[:STRUGGLEBUG,:STICKYWEB,:RAZORLEAF,:TRAILBLAZE].freeze,nil].freeze,
      [:MIGHTYENA,18,:INTIMIDATE,[:BITE,:TAKEDOWN,:HOWL,:FIREFANG].freeze,nil].freeze,
      [:POLTCHAGEIST,19,:HOSPITALITY,[:MEGADRAIN,:ASTONISH,:WITHDRAW,:STUNSPORE].freeze,nil].freeze,
    ].freeze,
    after:[
      [:MORPEKO,62,:HUNGERSWITCH,[:AURAWHEEL,:LASHOUT,:THUNDERWAVE,:SEEDBOMB].freeze,:FOCUSSASH].freeze,
      [:SWADLOON,63,:CHLOROPHYLL,[:BUGBUZZ,:STICKYWEB,:ENERGYBALL,:TRAILBLAZE].freeze,nil].freeze,
      [:MIGHTYENA,63,:INTIMIDATE,[:CRUNCH,:HOWL,:TAKEDOWN,:FIREFANG].freeze,nil].freeze,
      [:SINISTCHA,64,:HOSPITALITY,[:MATCHAGOTCHA,:SHADOWBALL,:FOULPLAY,:STUNSPORE].freeze,:OCCABERRY].freeze,
    ].freeze,
  }.freeze
  CASH={before:1064,after:3584}.freeze

  def self.phase(global)
    step=A.current_state(global).fetch(STATE,:none)
    raise ArgumentError,"Invalid Mask Festival save state" unless STEPS.include?(step)
    step
  end

  def self.place?(key,map,event,id,hero)
    row=BLUE_PALDEA_KITAKAMI_FESTIVAL[key]
    return false unless row && map && hero
    mid,xy,label=row
    map.map_id==mid && [hero.x,hero.y]==xy && F.owner?(map,event,id,label)
  end

  def self.record(global,before,to)
    return false unless A.current_state(global)==before
    global.instance_variable_set(A::STORE,before.merge(STATE=>to).freeze)
    true
  end

  def self.ready?(global,bag)
    D.ready?(global,bag) && A.current_state(global)[D::VISIT]==true
  end

  def self.register
    sample=GameData::Item.try_get(:TOWNMAP) || GameData::Item.try_get(:ROTOMCATALOG)
    return false unless sample && sample.is_key_item?
    names={STYLE=>"Cartão de Estilo Verde",BROKEN=>"Máscara Verde Danificada"}
    names.all? do |key,label|
      object=GameData::Item.try_get(key)
      if !object
        GameData::Item.register(id:key,real_name:label,real_name_plural:label,
          real_description:"Um item especial do Festival das Máscaras de Kitakami.",
          pocket:sample.pocket,price:0,consumable:false,show_quantity:false,flags:["KeyItem",OWNER])
        object=GameData::Item.try_get(key)
      end
      object && object.is_key_item? && object.pocket==sample.pocket && object.flags.include?(OWNER)
    end
  end

  def self.family(global:,map:,event:,id:,hero:,bag:,still_here:,talk:,items:)
    return :wrong_owner unless place?(:family,map,event,id,hero) && still_here.call
    return :locked unless bag && ready?(global,bag)
    before=A.current_state(global)
    now=phase(global)
    return :already_done unless [:none,:mask_found].include?(now)
    return :missing_mask if now==:mask_found && !bag.has?(BROKEN)
    if now==:none
      return :unavailable unless items.call && (bag.has?(STYLE) || bag.add(STYLE))
      return :not_finished unless talk.call(:prepare)
      return :wrong_owner unless still_here.call && place?(:family,map,event,id,hero)
      return record(global,before,:prepared) ? :prepared : :not_finished
    end
    return :not_finished unless talk.call(:lore)
    return :wrong_owner unless still_here.call && place?(:family,map,event,id,hero) && A.current_state(global)==before
    return :unavailable unless bag.remove(BROKEN)
    begin
      return :grandpa if record(global,before,:grandpa)
    rescue StandardError
      bag.add(BROKEN)
      raise
    end
    bag.add(BROKEN)
    :not_finished
  end

  def self.challenge(global:,map:,event:,id:,hero:,bag:,player:,still_here:,battle:)
    return :wrong_owner unless place?(:carmine,map,event,id,hero) && still_here.call
    return :locked unless ready?(global,bag) && phase(global)==:prepared && bag.has?(STYLE)
    return :need_pokemon unless player && player.party.any? { |mon| mon.able? }
    return :busy if @battle
    before=A.current_state(global)
    profile=D::G.base_ending?(global) ? :after : :before
    money=player.money
    @battle=true
    begin
      verdict=battle.call(profile,TEAM.fetch(profile))
      return :unfinished unless [1,2].include?(verdict) && still_here.call && A.current_state(global)==before
      if verdict==2
        player.heal_party if player.party.none? { |mon| mon.able? }
        return :lost
      end
      begin
        player.money=money+CASH.fetch(profile)
        return :duel_won if record(global,before,:duel_won)
      rescue StandardError
        player.money=money
        raise
      end
      player.money=money
      :unfinished
    ensure
      @battle=false
    end
  end

  def self.round(kind,global:,map:,event:,id:,hero:,bag:,now:,still_here:)
    return :wrong_owner unless place?(kind,map,event,id,hero) && still_here.call
    return :locked unless ready?(global,bag) && phase(global)==:duel_won
    return :expired unless now.is_a?(Numeric)
    run=@round
    if kind==:booth
      if !run || run[:global]!=global || now>run[:expires]
        @round={global:global,expires:now+LIMIT,colors:[]}
        return :started
      end
      return :incomplete unless COLORS.all? { |color| run[:colors].include?(color) }
      before=A.current_state(global)
      @round=nil
      return record(global,before,:game_won) ? :game_won : :incomplete
    end
    return :expired unless run && run[:global]==global && now<=run[:expires] && COLORS.include?(kind)
    return :already_popped if run[:colors].include?(kind)
    run[:colors]<<kind
    :popped
  end

  def self.mask(global:,map:,event:,id:,hero:,bag:,still_here:,talk:,items:)
    return :wrong_owner unless still_here.call && place?(:ogerpon,map,event,id,hero)
    before=A.current_state(global)
    return :locked unless ready?(global,bag) && phase(global)==:game_won
    return :not_finished unless talk.call==true && still_here.call && place?(:ogerpon,map,event,id,hero) &&
                               A.current_state(global)==before
    return :unavailable unless items.call && (bag.has?(BROKEN) || bag.add(BROKEN))
    record(global,before,:mask_found) ? :mask_found : :not_finished
  end

  def self.live(id,event)
    map=$game_map
    {global:$PokemonGlobal,map:map,event:event,id:id,hero:$game_player,bag:$bag,
     still_here:-> { $game_map.equal?(map) && !$game_temp.in_battle && !$game_temp.player_transferring }}
  end

  def self.scene(id,event,kind)
    ctx=live(id,event)
    case kind
    when :family
      if defined?(PaldeaKitakamiCrystal) && PaldeaKitakamiCrystal.ready?(ctx[:global],ctx[:bag]) &&
         [nil,:cluster].include?(PaldeaKitakamiCrystal.phase(ctx[:global]))
        return PaldeaKitakamiCrystal.on_scene(id,event,:family)
      end
      family(**ctx,items:method(:register),talk:-> (which) {
        if which==:prepare
          pbMessage("Avó: Este é seu Cartão de Estilo Verde. Venha participar do Festival das Máscaras!")
        else
          pbMessage("Avô: A lenda que contamos mudou com o tempo. Ogerpon perdeu seu amigo tentando proteger as máscaras dos três ladrões.")
          pbMessage("Avô: Vou guardar a máscara e descobrir como consertá-la. Volte ao trabalho de campo com Kieran.")
        end
        true
      })
    when :carmine
      result=challenge(**ctx,player:$player,battle:-> (profile,roster) {
        PaldeaMossuiRuntime.battle(profile,roster,version:1,prompt:"Carmine: Não achei uma máscara extra. Quer batalhar antes de irmos ao festival?")
      })
      pbMessage("Carmine: A festa é no salão. O Kieran quer jogar nas barracas.") if result==:duel_won
      result
    when :ogerpon
      mask(**ctx,items:method(:register),talk:-> {
        pbMessage("A pequena figura mascarada se assusta com a chegada de Carmine e foge. A máscara caiu na escada.")
        pbMessage("Carmine: Vamos mostrar esta máscara ao meu avô.")
        true
      })
    else
      result=round(kind,**ctx,now:Process.clock_gettime(Process::CLOCK_MONOTONIC))
      case result
      when :started then pbMessage("Estoure um balão de cada cor e volte à cesta em até 70 segundos.")
      when :incomplete then pbMessage("Ainda falta uma cor para completar a cesta.")
      when :game_won
        if GameData::Item.exists?(:EXPCHARM) && !$bag.has?(:EXPCHARM)
          $bag.add(:EXPCHARM)
        end
        pbMessage("Você completou o desafio das quatro frutas. Há alguém com uma máscara perto da escada.")
      end
      result
    end
  end
end

PaldeaKitakamiFestival.register if defined?(GameData::Item)

BLUE_PALDEA_KITAKAMI_FINAL_SIGN={
to_fields:[8065,[2, 22].freeze,"Paldea: Apple Hills toward Wistful Fields [QA]".freeze].freeze,
from_fields:[8066,[58, 95].freeze,"Paldea: Wistful Fields toward Apple Hills [QA]".freeze].freeze,
to_paradise:[8066,[22, 5].freeze,"Paldea: Wistful Fields toward Paradise Barrens [QA]".freeze].freeze,
from_paradise:[8069,[15, 58].freeze,"Paldea: Paradise Barrens toward Wistful Fields [QA]".freeze].freeze,
kieran:[8069,[32, 31].freeze,"Paldea: Kieran at the final Kitakami sign [QA]".freeze].freeze,
photo:[8069,[33, 31].freeze,"Paldea: Third sign: Paradise Barrens [QA]".freeze].freeze
}.freeze
# Third fieldwork board. Transfers rely on two overlapping artwork road edges.
module PaldeaKitakamiFinalSign
  F=PaldeaKitakamiFestival
  D=F::D
  S=D::S
  A=S::A
  KEY="paldea.story.teal_mask.final_board.v1".freeze
  STAGES=[:hint,:duel,:photo,:rest].freeze
  PORTALS=[:to_fields,:from_fields,:to_paradise,:from_paradise].freeze
  CASH={before:1100,after:2948}.freeze
  TEAM={
    before:[
      [:YANMA,22,:COMPOUNDEYES,[:QUICKATTACK,:AIRCUTTER,:SWIFT,:STRUGGLEBUG].freeze].freeze,
      [:POLIWHIRL,22,:WATERABSORB,[:WATERPULSE,:TAKEDOWN,:MUDSHOT,:HAZE].freeze].freeze,
      [:FURRET,23,:RUNAWAY,[:TAKEDOWN,:DIG,:BABYDOLLEYES,:SLASH].freeze].freeze,
      [:DIPPLIN,25,:SUPERSWEETSYRUP,[:SYRUPBOMB,:DOUBLEHIT,:DRAGONBREATH,:DEFENSECURL].freeze].freeze,
    ].freeze,
    after:[
      [:YANMA,64,:COMPOUNDEYES,[:BUGBUZZ,:AIRCUTTER,:GIGADRAIN,:QUICKATTACK].freeze].freeze,
      [:FURRET,64,:FRISK,[:SUCKERPUNCH,:DOUBLEEDGE,:TIDYUP,:SUPERFANG].freeze].freeze,
      [:POLIWRATH,66,:WATERABSORB,[:HYDROPUMP,:HAZE,:BRICKBREAK,:EARTHPOWER].freeze].freeze,
      [:DIPPLIN,67,:SUPERSWEETSYRUP,[:SYRUPBOMB,:DRAGONPULSE,:ENERGYBALL,:DOUBLEHIT].freeze].freeze,
    ].freeze,
  }.freeze

  def self.phase(global)
    v=A.current_state(global)[KEY]
    raise ArgumentError,"Invalid third board phase" unless v.nil? || STAGES.include?(v)
    v
  end

  def self.place?(kind,map,event,id,hero)
    spec=BLUE_PALDEA_KITAKAMI_FINAL_SIGN[kind]
    return false unless spec && hero && map
    mid,xy,label=spec
    map.map_id==mid && [hero.x,hero.y]==xy && D::F.owner?(map,event,id,label)
  end

  def self.ready?(global,bag)
    F.phase(global)==:grandpa && D.ready?(global,bag)
  end

  def self.record(global,before,step)
    return false unless A.current_state(global)==before
    global.instance_variable_set(A::STORE,before.merge(KEY=>step).freeze)
    true
  end

  def self.transfer(kind,global:,map:,event:,id:,hero:,bag:,still_here:)
    return false unless PORTALS.include?(kind) && still_here.call && place?(kind,map,event,id,hero)
    return true if [:from_fields,:from_paradise].include?(kind)
    ready?(global,bag) && !!phase(global)
  end

  def self.progress(kind,global:,map:,event:,id:,hero:,bag:,still_here:,present:,healer:nil)
    valid=-> {
      case kind
      when :hint then S.place?(:kieran,map,event,id,hero)
      when :rest then S::S.owner?(map,event,id,hero)
      when :photo then place?(:photo,map,event,id,hero)
      else false
      end
    }
    return :wrong_owner unless valid.call && still_here.call
    return :locked unless ready?(global,bag)
    prior={hint:nil,photo: :duel,rest: :photo}.fetch(kind)
    return :locked unless phase(global)==prior
    before=A.current_state(global)
    return :declined unless present.call(kind)==true
    return :wrong_owner unless valid.call && still_here.call && A.current_state(global)==before
    if kind==:rest
      return :locked unless healer
      healer.call
    end
    record(global,before,kind) ? kind : :wrong_owner
  end

  def self.challenge(global:,map:,event:,id:,hero:,bag:,still_here:,player:,battle:)
    return :wrong_owner unless place?(:kieran,map,event,id,hero) && still_here.call
    return :locked unless ready?(global,bag) && phase(global)==:hint
    return :busy if @active
    return :need_party unless player && player.party.any?(&:able?)
    @active=true
    before=A.current_state(global)
    begin
      profile=D::G.base_ending?(global) ? :after : :before
      money=player.money
      verdict=battle.call(profile,TEAM.fetch(profile))
      return :unfinished unless [1,2].include?(verdict) && still_here.call && A.current_state(global)==before
      if verdict==2
        player.heal_party if player.party.none?(&:able?)
        return :lost
      end
      begin
        player.money=money+CASH.fetch(profile)
        return :duel if record(global,before,:duel)
      rescue StandardError
        player.money=money
        raise
      end
      player.money=money
      :unfinished
    ensure
      @active=false
    end
  end

  def self.live(id,event)
    map=$game_map
    {global:$PokemonGlobal,map:map,event:event,id:id,hero:$game_player,bag:$bag,
     still_here:-> { $game_map.equal?(map) && !$game_temp.in_battle && !$game_temp.player_transferring }}
  end

  def self.pass?(id,event,kind); transfer(kind,**live(id,event)); end

  def self.story(id,event,kind)
    progress(kind,**live(id,event),healer:-> { $player.heal_party },present:-> (step) {
      case step
      when :hint
        pbMessage("Kieran: Vamos terminar a tarefa. Vá a oeste pelos pomares, atravesse os Campos Tristões e me encontre em Paradise Barrens.")
        true
      when :photo then pbConfirmMessage("Registrar a terceira placa com o Roto-Stick?")
      when :rest then pbConfirmMessage("Responsável: Terminou as três fotos! Quer descansar no Centro?")
      else false
      end
    })
  end

  def self.battle_here(id,event)
    result=challenge(**live(id,event),player:$player,battle:-> (profile,roster) {
      S.trainer_battle(profile,roster,version:2,prompt:"Kieran: Eu já conhecia as lendas sobre o ogro. Quero batalhar antes da foto.")
    })
    pbMessage("Kieran: Podemos tirar a última foto agora.") if result==:duel
    result
  end
end

BLUE_PALDEA_KITAKAMI_CRYSTAL={
go:[8076,[62, 51].freeze,"Paldea: Oni Mountain path to Crystal Pool [QA]".freeze].freeze,
return:[8080,[12, 3].freeze,"Paldea: Crystal Pool path back to Oni Mountain [QA]".freeze].freeze,
carmine:[8080,[15, 6].freeze,"Paldea: Carmine waits at Crystal Pool [QA]".freeze].freeze,
collect:[8080,[14, 7].freeze,"Paldea: Place where Milotic left the Crystal Cluster [QA]".freeze].freeze
}.freeze
# Kitakami Crystal Pool: actual two versus one battle with Carmine and a non-catchable Milotic.
module PaldeaKitakamiCrystal
  T=PaldeaKitakamiFinalSign
  F=T::F
  D=T::D
  A=T::A
  KEY="paldea.story.teal_mask.crystal_pool.v1".freeze
  CLUSTER=:PALDEA_CRYSTAL_CLUSTER
  OWNER="PaldeaKitakamiCrystalPool".freeze
  STEPS=[:summit,:milotic,:cluster,:theft].freeze
  FOE={
    before:[30,[:TWISTER,:WATERPULSE,:DISARMINGVOICE,:RAINDANCE].freeze].freeze,
    after:[73,[:DRAGONPULSE,:SURF,:ICEBEAM,:RAINDANCE].freeze].freeze,
  }.freeze

  def self.phase(global)
    step=A.current_state(global)[KEY]
    raise ArgumentError,"Invalid Crystal Pool state" unless step.nil? || STEPS.include?(step)
    step
  end

  def self.ready?(global,bag)
    T.phase(global)==:rest && T.ready?(global,bag)
  end

  def self.place?(kind,map,event,id,hero)
    return F.place?(:family,map,event,id,hero) if kind==:family
    row=BLUE_PALDEA_KITAKAMI_CRYSTAL[kind]
    return false unless row && map && hero
    mid,xy,label=row
    map.map_id==mid && [hero.x,hero.y]==xy && D::F.owner?(map,event,id,label)
  end

  def self.commit_for(key,global,before,value)
    return false unless A.current_state(global)==before
    global.instance_variable_set(A::STORE,before.merge(key=>value).freeze)
    true
  end

  def self.commit(global,before,value)
    commit_for(KEY,global,before,value)
  end

  def self.register
    stock=GameData::Item.try_get(:TOWNMAP) || GameData::Item.try_get(:ROTOMCATALOG)
    return false unless stock && stock.is_key_item?
    item=GameData::Item.try_get(CLUSTER)
    unless item
      GameData::Item.register(id:CLUSTER,real_name:"Aglomerado de Cristal",real_name_plural:"Aglomerados de Cristal",
        real_description:"Cristais da lagoa de Kitakami, usados para reparar a máscara.",
        price:0,pocket:stock.pocket,consumable:false,show_quantity:false,flags:["KeyItem",OWNER])
      item=GameData::Item.try_get(CLUSTER)
    end
    item && item.is_key_item? && item.flags.include?(OWNER) && item.pocket==stock.pocket
  end

  def self.interact(kind,global:,map:,event:,id:,hero:,bag:,still_here:,present:,register:)
    return :wrong_owner unless place?(kind,map,event,id,hero) && still_here.call
    return :locked unless ready?(global,bag)
    before=A.current_state(global)
    old=phase(global)
    next_step={[:family,nil]=>:summit,[:collect,:milotic]=>:cluster,[:family,:cluster]=>:theft}[[kind,old]]
    return :locked unless next_step
    return :missing_cluster if next_step==:theft && !bag.has?(CLUSTER)
    return :declined unless present.call(next_step)==true
    return :wrong_owner unless place?(kind,map,event,id,hero) && still_here.call && A.current_state(global)==before
    if next_step==:cluster
      return :no_space unless register.call && (bag.has?(CLUSTER) || bag.add(CLUSTER))
    end
    if next_step==:theft
      return :missing_cluster unless bag.remove(CLUSTER)
      begin
        return :theft if commit(global,before,:theft)
      rescue StandardError
        bag.add(CLUSTER)
        raise
      end
      bag.add(CLUSTER)
      return :wrong_owner
    end
    commit(global,before,next_step) ? next_step : :wrong_owner
  end

  def self.challenge(global:,map:,event:,id:,hero:,bag:,still_here:,player:,battle:)
    return :wrong_owner unless place?(:carmine,map,event,id,hero) && still_here.call
    return :locked unless ready?(global,bag) && phase(global)==:summit
    return :need_party unless player && player.party.any?(&:able?)
    return :busy if @active
    @active=true
    begin
      before=A.current_state(global)
      profile=D::G.base_ending?(global) ? :after : :before
      result=battle.call(profile,FOE.fetch(profile))
      return :unfinished unless [1,2].include?(result) && still_here.call && A.current_state(global)==before
      if result==2
        player.heal_party if player.party.none?(&:able?)
        return :lost
      end
      commit(global,before,:milotic) ? :milotic : :unfinished
    ensure
      @active=false
    end
  end

  module ProtectCrystalMilotic
    def pbRegisterItem(idx,item,*args)
      sealed=PaldeaKitakamiCrystal.locked_milotic
      if sealed && @party2&.any? { |mon| mon.equal?(sealed) } && GameData::Item.try_get(item)&.is_poke_ball?
        pbDisplay("Este Pokémon não pode ser capturado.")
        return false
      end
      super
    end
  end

  def self.locked_milotic; @locked_milotic; end

  def self.make_mon(species,level,ability,moves,item=nil,gender=nil,form:nil)
    return nil unless GameData::Species.exists?(species) && GameData::Ability.exists?(ability) &&
                      moves.all? { |m| GameData::Move.exists?(m) } && (!item || GameData::Item.exists?(item))
    pkmn=Pokemon.new(species,level)
    unless form.nil?
      data=GameData::Species.get_species_form(species,form)
      return nil unless data && data.form==form
      pkmn.form=form
      if pkmn.respond_to?(:tera_type=) && species==:OGERPON
        pkmn.tera_type=[:GRASS,:WATER,:FIRE,:ROCK].fetch(form)
      end
      return nil unless pkmn.form==form
    end
    pkmn.ability=ability
    pkmn.item=item if item
    pkmn.gender=gender unless gender.nil?
    pkmn.moves=moves.map { |move| Pokemon::Move.new(move) }
    pkmn.shiny=false
    return nil unless pkmn.ability_id==ability && pkmn.item_id==item && pkmn.moves.map(&:id)==moves
    pkmn
  end

  def self.battle(profile,foe)
    wild_partnership(profile,:MILOTIC,foe[0],:MARVELSCALE,foe[1],gender:1,iv:20,
      partner_battle:true,intro:"Carmine: Um Milotic! Agora é nós dois contra ele.")
  end

  def self.wild_partnership(profile,species,level,ability,moves,gender:,iv:,partner_battle:,intro:,form:nil,item:nil,force_wild_tera:false)
    return nil if BattleCreationHelperMethods.skip_battle? || !$game_temp.battle_rules.empty? ||
                  $PokemonGlobal.partner || !Battle.method_defined?(:pbRegisterItem)
    adapter=PaldeaMossuiRuntime
    ally=nil
    if partner_battle
      type=GameData::TrainerType.try_get(adapter::TYPE)
      return nil if type && !type.flags.include?(adapter::IDENTITY)
      unless type
        return nil unless pbResolveBitmap("Graphics/Trainers/#{adapter::TYPE}") &&
                          pbResolveBitmap("Graphics/Characters/trainer_#{adapter::TYPE}")
        GameData::TrainerType.register(id:adapter::TYPE,real_name:"Treinadora Pokémon",gender:1,
                                       base_money:56,skill_level:50,flags:[adapter::IDENTITY])
      end
      mate=NPCTrainer.new("Carmine",adapter::TYPE)
      party=F::TEAM.fetch(profile).each_with_index.map do |(name,lv,abil,mv,held),i|
        size=profile==:before ? 20 : (i==0 ? 63 : lv)
        make_mon(name,size,abil,mv,held,i==3 ? nil : 1)
      end
      return nil if party.any?(&:nil?)
      ally=[adapter::TYPE,"Carmine",mate.id,party]
    end
    mon=make_mon(species,level,ability,moves,item,gender,form:form)
    return nil unless mon
    mon.iv.each_key { |stat| mon.iv[stat]=iv } unless iv.nil?
    mon.calc_stats
    Battle.prepend(ProtectCrystalMilotic) unless Battle.ancestors.include?(ProtectCrystalMilotic)
    pbMessage(intro)
    begin
      $PokemonGlobal.partner=ally if ally
      @locked_milotic=mon
      [partner_battle ? "2v1" : "single","canLose","cannotRun"].each { |rule| setBattleRule(rule) }
      setBattleRule("wildTerastallize") if force_wild_tera
      setBattleRule("outcomeVar",0)
      WildBattle.start_core(mon)
    ensure
      @locked_milotic=nil
      $PokemonGlobal.partner=nil if ally && $PokemonGlobal.partner.equal?(ally)
      $game_temp.clear_battle_rules
    end
  end

  def self.live(id,event)
    map=$game_map
    {global:$PokemonGlobal,map:map,event:event,id:id,hero:$game_player,bag:$bag,
     still_here:-> { $game_map.equal?(map) && !$game_temp.in_battle && !$game_temp.player_transferring }}
  end

  def self.pass?(id,event,kind)
    ctx=live(id,event)
    return false unless ctx[:still_here].call && place?(kind,ctx[:map],event,id,ctx[:hero])
    kind==:return || (kind==:go && ready?(ctx[:global],ctx[:bag]) && !!phase(ctx[:global]))
  end

  def self.on_carmine(id,event)
    result=challenge(**live(id,event),player:$player,battle:method(:battle))
    pbMessage("Milotic voltou à água e deixou cristais na margem. Briar diz que eles reagem à energia Terastal.") if result==:milotic
    result
  end

  def self.on_scene(id,event,kind)
    interact(kind,**live(id,event),register:method(:register),present:-> (step) {
      case step
      when :summit then pbMessage("Avô: Para consertar a máscara, preciso de um aglomerado. Procure a Lagoa de Cristal no alto da montanha.")
      when :cluster then pbMessage("Você recolheu o Aglomerado de Cristal.")
      when :theft then pbMessage("Avô: Obrigado pelo cristal. O Kieran levou a máscara para a Praça da Lealdade.")
      end
      true
    })
  end
end

PaldeaKitakamiCrystal.register if defined?(GameData::Item)

BLUE_PALDEA_KITAKAMI_REVIVAL={
kieran:[8075,[9, 10].freeze,"Paldea: Kieran returns the mask at Loyalty Plaza [QA]".freeze].freeze,
memorial:[8075,[10, 9].freeze,"Paldea: The Loyalty Plaza memorial awakens [QA]".freeze].freeze,
hall:[8073,[14, 12].freeze,"Paldea: Caretaker at Kitakami Hall reports where the masks went [QA]".freeze].freeze
}.freeze
# The last Loyalty Plaza duel and the witnessed return of the Loyal Three.
module PaldeaKitakamiRevival
  C=PaldeaKitakamiCrystal
  A=C::A
  S=C::D::S
  KEY="paldea.story.teal_mask.loyalty_plaza.v1".freeze
  RETURNED=:PALDEA_RECOVERED_TEAL_MASK
  TEAM={
    before:[
      [:YANMA,26,:COMPOUNDEYES,[:QUICKATTACK,:AIRCUTTER,:SWIFT,:BUGBUZZ].freeze].freeze,
      [:GLIGAR,25,:HYPERCUTTER,[:AERIALACE,:BULLDOZE,:FURYCUTTER,:QUICKATTACK].freeze].freeze,
      [:CRAMORANT,25,:GULPMISSILE,[:DIVE,:PLUCK,:FURYATTACK,:SURF].freeze].freeze,
      [:DIPPLIN,26,:SUPERSWEETSYRUP,[:SYRUPBOMB,:DOUBLEHIT,:DRAGONBREATH,:DEFENSECURL].freeze].freeze,
      [:POLIWHIRL,28,:WATERABSORB,[:LIQUIDATION,:BRICKBREAK,:TAKEDOWN,:MUDSHOT].freeze].freeze,
    ].freeze,
    after:[
      [:YANMEGA,68,:TINTEDLENS,[:BUGBUZZ,:AIRSLASH,:GIGADRAIN,:QUICKATTACK].freeze].freeze,
      [:GLIGAR,66,:HYPERCUTTER,[:EARTHQUAKE,:ROCKTOMB,:DUALWINGBEAT,:XSCISSOR].freeze].freeze,
      [:CRAMORANT,65,:GULPMISSILE,[:DIVE,:AIRSLASH,:THRASH,:SURF].freeze].freeze,
      [:DIPPLIN,69,:SUPERSWEETSYRUP,[:SYRUPBOMB,:DRAGONPULSE,:ENERGYBALL,:DOUBLEHIT].freeze].freeze,
      [:POLIWRATH,71,:WATERABSORB,[:HYDROPUMP,:HAZE,:BRICKBREAK,:EARTHPOWER].freeze].freeze,
    ].freeze,
  }.freeze
  CASH={before:1232,after:3124}.freeze

  def self.phase(global)
    value=A.current_state(global)[KEY]
    raise ArgumentError,"Invalid Loyalty Plaza chapter" unless value.nil? || [:duel,:mask,:revived,:hall].include?(value)
    value
  end

  def self.place?(kind,map,event,id,hero)
    t=BLUE_PALDEA_KITAKAMI_REVIVAL[kind]
    return false unless t && map && hero
    mid,xy,label=t
    map.map_id==mid && [hero.x,hero.y]==xy && C::D::F.owner?(map,event,id,label)
  end

  def self.ready?(global,bag)
    C.ready?(global,bag) && C.phase(global)==:theft
  end

  def self.register
    sample=GameData::Item.try_get(:TOWNMAP) || GameData::Item.try_get(:ROTOMCATALOG)
    return false unless sample && sample.is_key_item?
    item=GameData::Item.try_get(RETURNED)
    if !item
      GameData::Item.register(id:RETURNED,real_name:"Máscara Verde Recuperada",real_name_plural:"Máscaras Verdes Recuperadas",
        real_description:"A máscara que Kieran devolveu na Praça da Lealdade.",pocket:sample.pocket,
        price:0,consumable:false,show_quantity:false,flags:["KeyItem","PaldeaKitakamiRecoveredTealMask"])
      item=GameData::Item.try_get(RETURNED)
    end
    item && item.is_key_item? && item.pocket==sample.pocket && item.flags.include?("PaldeaKitakamiRecoveredTealMask")
  end

  def self.challenge(global:,map:,event:,id:,hero:,bag:,player:,still_here:,battle:)
    return :wrong_owner unless place?(:kieran,map,event,id,hero) && still_here.call
    return :locked unless ready?(global,bag) && phase(global).nil?
    return :busy if @active
    return :need_party unless player && player.party.any?(&:able?)
    @active=true
    before=A.current_state(global)
    begin
      profile=C::D::G.base_ending?(global) ? :after : :before
      money=player.money
      verdict=battle.call(profile,TEAM.fetch(profile))
      return :unfinished unless [1,2].include?(verdict) && still_here.call && A.current_state(global)==before
      if verdict==2
        player.heal_party if player.party.none?(&:able?)
        return :lost
      end
      begin
        player.money=money+CASH.fetch(profile)
        return :duel if C.commit_for(KEY,global,before,:duel)
      rescue StandardError
        player.money=money
        raise
      end
      player.money=money
      :unfinished
    ensure
      @active=false
    end
  end

  def self.progress(kind,global:,map:,event:,id:,hero:,bag:,still_here:,present:,register:)
    return :wrong_owner unless still_here.call && place?(kind,map,event,id,hero)
    return :locked unless ready?(global,bag)
    prior,target={kieran:[:duel,:mask],memorial:[:mask,:revived],hall:[:revived,:hall]}.fetch(kind)
    return :locked unless phase(global)==prior
    before=A.current_state(global)
    return :declined unless present.call(target)==true
    return :wrong_owner unless still_here.call && place?(kind,map,event,id,hero) && A.current_state(global)==before
    return :missing_mask if kind!=:kieran && !bag.has?(RETURNED)
    return :no_space if kind==:kieran && !(register.call && (bag.has?(RETURNED) || bag.add(RETURNED)))
    C.commit_for(KEY,global,before,target) ? target : :wrong_owner
  end

  def self.on_act(id,event,kind)
    if kind==:kieran && phase($PokemonGlobal).nil?
      won=challenge(**C.live(id,event),player:$player,battle:-> (profile,roster) {
        S.trainer_battle(profile,roster,version:3,prompt:"Kieran: Você escondeu a verdade sobre o ogro. Quero batalhar antes de devolver a máscara.")
      })
      return won unless won==:duel
    end
    progress(kind,**C.live(id,event),register:method(:register),present:-> (step) {
      case step
      when :mask then pbMessage("Kieran devolve a máscara e vai embora. Algo começou a tremer no monumento.")
      when :revived then pbMessage("Os Três Leais retornam e fogem para o Salão de Kitakami. Carmine pede que você a encontre lá.")
      when :hall then pbMessage("Responsável: Os três saíram daqui com as máscaras da festa e seguiram para a gruta do ogro.")
      end
      true
    })
  end
end

PaldeaKitakamiRevival.register if defined?(GameData::Item)

BLUE_PALDEA_KITAKAMI_MASKS={
raid:[8076,[96, 50].freeze,"Paldea: Munkidori outside the Dreaded Den [QA]".freeze].freeze,
ogerpon:[8078,[11, 9].freeze,"Paldea: Ogerpon at home in the Dreaded Den [QA]".freeze].freeze,
clue_water:[8063,[10, 16].freeze,"Paldea: Mossui witness near the west lane [QA]".freeze].freeze,
clue_west:[8063,[12, 17].freeze,"Paldea: Mossui witness near the Community Center [QA]".freeze].freeze,
clue_peak:[8063,[20, 18].freeze,"Paldea: Mossui witness by the east bridge [QA]".freeze].freeze,
okidogi:[8069,[18, 18].freeze,"Paldea: Okidogi in Paradise Barrens [QA]".freeze].freeze,
munkidori:[8066,[18, 101].freeze,"Paldea: Munkidori by Wisteria Pond [QA]".freeze].freeze,
flee:[8076,[107, 66].freeze,"Paldea: Fezandipiti takes wing in Oni Mountain [QA]".freeze].freeze,
fezandipiti:[8076,[113, 61].freeze,"Paldea: Fezandipiti on the eastern Oni Mountain trail [QA]".freeze].freeze
}.freeze
# Recover each of the three Ogerpon masks through a genuine non-catchable encounter.
module PaldeaKitakamiMasks
  R=PaldeaKitakamiRevival
  C=R::C
  A=R::A
  STATE="paldea.story.teal_mask.masks_hunt.v1".freeze
  HUNTS=[:okidogi,:munkidori,:fezandipiti].freeze
  CLUES=[:clue_west,:clue_water,:clue_peak].freeze
  STOCK={okidogi: :CORNERSTONEMASK,munkidori: :WELLSPRINGMASK,fezandipiti: :HEARTHFLAMEMASK}.freeze
  # Native held items when they exist in the compiled donor, otherwise a unique safe story item.
  FALLBACK={okidogi: :PALDEA_CORNERSTONE_MASK,munkidori: :PALDEA_WELLSPRING_MASK,
            fezandipiti: :PALDEA_HEARTHFLAME_MASK}.freeze
  OWNER="PaldeaKitakamiMasksHunt".freeze
  ROSTERS={
    raid:[:MUNKIDORI,[30,[:CONFUSION,:CLEARSMOG,:PSYBEAM,:SPITE].freeze].freeze,
                     [70,[:PSYCHIC,:SLUDGEWAVE,:NASTYPLOT,:FUTURESIGHT].freeze].freeze].freeze,
    okidogi:[:OKIDOGI,[35,[:BITE,:POISONFANG,:LOWKICK,:BRUTALSWING].freeze].freeze,
                      [85,[:CRUNCH,:CLOSECOMBAT,:BRUTALSWING,:POISONJAB].freeze].freeze].freeze,
    munkidori:[:MUNKIDORI,[35,[:BITE,:CLEARSMOG,:PSYBEAM,:SPITE].freeze].freeze,
                         [85,[:PSYCHIC,:SLUDGEWAVE,:SHADOWBALL,:NASTYPLOT].freeze].freeze].freeze,
    fezandipiti:[:FEZANDIPITI,[35,[:QUICKATTACK,:WINGATTACK,:POISONJAB,:DAZZLINGGLEAM].freeze].freeze,
                             [85,[:CROSSPOISON,:PLAYROUGH,:DUALWINGBEAT,:DAZZLINGGLEAM].freeze].freeze].freeze,
  }.freeze
  EMPTY={step: :awaiting_den,clues:[].freeze,wins:[].freeze,held:[].freeze,flown:false}.freeze
  STEPS=[:awaiting_den,:repelled,:returned,:hunt,:all].freeze

  def self.state(global)
    data=A.current_state(global)[STATE] || EMPTY
    unless data.is_a?(Hash) && data.keys.sort==[:clues,:flown,:held,:step,:wins] && STEPS.include?(data[:step]) &&
           [true,false].include?(data[:flown]) && [:clues,:wins,:held].all? { |k|
             key=k==:clues ? CLUES : HUNTS
             data[k].is_a?(Array) && data[k].uniq==data[k] && (data[k]-key).empty?
           } && (data[:held]-data[:wins]).empty?
      raise ArgumentError,"Invalid Mask Retrieval Squad state"
    end
    data
  end

  def self.ready?(global,bag)
    R.ready?(global,bag) && R.phase(global)==:hall
  end

  def self.place?(kind,map,event,id,hero)
    row=BLUE_PALDEA_KITAKAMI_MASKS[kind]
    return false unless row && map && hero
    mid,xy,name=row
    map.map_id==mid && [hero.x,hero.y]==xy && C::D::F.owner?(map,event,id,name)
  end

  def self.species(kind,profile)
    name,early,late=ROSTERS.fetch(kind)
    level,moves=(profile==:after ? late : early)
    [name,level,moves]
  end

  def self.mask_id(kind)
    stock=GameData::Item.try_get(STOCK.fetch(kind))
    return stock.id if stock
    key=FALLBACK.fetch(kind)
    native=GameData::Item.try_get(:TOWNMAP) || GameData::Item.try_get(:ROTOMCATALOG)
    return nil unless native && native.is_key_item?
    existing=GameData::Item.try_get(key)
    unless existing
      label={okidogi:"Máscara Angular",munkidori:"Máscara da Nascente",fezandipiti:"Máscara Ígnea"}.fetch(kind)
      GameData::Item.register(id:key,real_name:label,real_name_plural:label,price:0,pocket:native.pocket,
        consumable:false,show_quantity:false,real_description:"Máscara que pertence a Ogerpon.",
        flags:["KeyItem",OWNER])
      existing=GameData::Item.try_get(key)
    end
    existing && existing.is_key_item? && existing.flags.include?(OWNER) ? key : nil
  end

  def self.act(kind,global:,map:,event:,id:,hero:,bag:,still_here:,present:,item:)
    return :wrong_owner unless still_here.call && place?(kind,map,event,id,hero)
    return :locked unless ready?(global,bag)
    old=state(global)
    before=A.current_state(global)
    mutation=nil
    if kind==:ogerpon && old[:step]==:repelled
      return :missing unless bag.has?(R::RETURNED)
      mutation={step: :returned}
    elsif CLUES.include?(kind) && old[:step]==:returned && !old[:clues].include?(kind)
      mutation={clues:(old[:clues]+[kind]).freeze}
    elsif kind==:ogerpon && old[:step]==:returned
      return :need_clues unless (CLUES-old[:clues]).empty?
      mutation={step: :hunt}
    elsif kind==:flee && old[:step]==:hunt && !old[:flown]
      mutation={flown:true}
    elsif HUNTS.include?(kind) && old[:step]==:hunt && old[:wins].include?(kind) && !old[:held].include?(kind)
      held=(old[:held]+[kind]).freeze
      mutation={held:held}
      mutation[:step]=:all if (HUNTS-held).empty?
    end
    return :locked unless mutation
    return :declined unless present.call(kind,mutation)==true
    return :wrong_owner unless still_here.call && place?(kind,map,event,id,hero) && before==A.current_state(global)
    if mutation[:held]
      id=item.call(kind)
      return :no_space unless id && (bag.has?(id) || bag.add(id))
    end
    took=mutation[:step]==:returned && kind==:ogerpon
    return :missing if took && !bag.remove(R::RETURNED)
    begin
      return mutation if C.commit_for(STATE,global,before,old.merge(mutation).freeze)
    rescue StandardError
      bag.add(R::RETURNED) if took
      raise
    end
    bag.add(R::RETURNED) if took
    :wrong_owner
  end

  def self.challenge(kind,global:,map:,event:,id:,hero:,bag:,still_here:,player:,battle:)
    return :wrong_owner unless still_here.call && place?(kind,map,event,id,hero)
    return :locked unless ready?(global,bag)
    old=state(global)
    valid=kind==:raid ? old[:step]==:awaiting_den :
          (HUNTS.include?(kind) && old[:step]==:hunt && !old[:wins].include?(kind) &&
            (kind!=:fezandipiti || old[:flown]))
    return :locked unless valid && player && player.party.any?(&:able?)
    return :busy if @active
    @active=true
    before=A.current_state(global)
    begin
      profile=C::D::G.base_ending?(global) ? :after : :before
      verdict=battle.call(kind,profile,species(kind,profile))
      return :unfinished unless [1,2].include?(verdict) && still_here.call && before==A.current_state(global)
      if verdict==2
        player.heal_party if player.party.none?(&:able?)
        return :lost
      end
      updated=kind==:raid ? old.merge(step: :repelled) : old.merge(wins:(old[:wins]+[kind]).freeze)
      C.commit_for(STATE,global,before,updated.freeze) ? :won : :unfinished
    ensure
      @active=false
    end
  end

  def self.battle(origin,profile,foe)
    name,level,moves=foe
    C.wild_partnership(profile,name,level,:TOXICCHAIN,moves,gender:0,iv:nil,
      partner_battle:origin!=:raid,
      intro:origin==:raid ? "Munkidori protege a entrada da gruta!" : "Carmine: Vamos recuperar a máscara!")
  end

  def self.on_act(id,event,kind)
    ctx=C.live(id,event)
    if kind==:ogerpon && defined?(PaldeaKitakamiEnding) && state(ctx[:global])[:step]==:all
      return PaldeaKitakamiEnding.on_ogerpon(id,event)
    end
    if ([:raid]+HUNTS).include?(kind) && !state(ctx[:global])[:wins].include?(kind)
      result=challenge(kind,**ctx,player:$player,battle:method(:battle))
      return result unless result==:won
      if kind==:raid
        pbMessage("Munkidori foge com os outros dois. Ogerpon está dentro da gruta.")
        return result
      end
    end
    act(kind,**ctx,item:method(:mask_id),present:-> (key,change) {
      if change[:held]
        pbMessage("O Pokémon deixou a máscara de Ogerpon para trás.")
      elsif key==:flee
        pbMessage("Fezandipiti voa para o outro lado da trilha de Oni Mountain.")
      elsif key==:ogerpon && change[:step]==:returned
        pbMessage("Ogerpon aceita sua máscara. Carmine pede para descobrir onde os outros três Pokémon se esconderam.")
      elsif key==:ogerpon
        pbMessage("Carmine: Pelas pistas, procure a lagoa nos campos, o norte de Paradise Barrens e a trilha de Oni Mountain.")
      elsif key==:clue_water
        pbMessage("Morador: Vi Munkidori perto da lagoa de Wisteria.")
      elsif key==:clue_west
        pbMessage("Moradora: Okidogi foi para a parte mais seca de Paradise Barrens.")
      elsif key==:clue_peak
        pbMessage("Morador: Uma ave rondava o lado leste de Oni Mountain.")
      end
      true
    })
  end
end

BLUE_PALDEA_KITAKAMI_ENDING={
apology:[8063,[18, 17].freeze,"Paldea: Mossui apologizes to Ogerpon [QA]".freeze].freeze,
kieran:[8076,[95, 50].freeze,"Paldea: Kieran's final trial at the Dreaded Den [QA]".freeze].freeze,
carmine:[8075,[13, 11].freeze,"Paldea: Carmine's farewell battle at Loyalty Plaza [QA]".freeze].freeze
}.freeze
# Teal Mask finale. Four successive real RGSS battles follow the original mask order.
# The cross-DLC completion bit is awarded only after capture, the final Carmine duel and the farewell.
module PaldeaKitakamiEnding
  M=PaldeaKitakamiMasks
  A=M::A
  C=M::C
  S=C::D::S
  KEY="paldea.story.teal_mask.finale.v1".freeze
  CREDIT=PaldeaExpansionGate::TEAL_MASK_ENDING
  EMPTY={step: :awaiting_mossui,mask:0,personal_id:nil}.freeze
  STEPS=[:awaiting_mossui,:apology,:duel,:ogerpon,:caught,:farewell,:ended].freeze
  ORDER=[
    [2,:MOLDBREAKER,:HEARTHFLAMEMASK,"Ígnea"].freeze,
    [1,:WATERABSORB,:WELLSPRINGMASK,"da Nascente"].freeze,
    [3,:STURDY,:CORNERSTONEMASK,"Angular"].freeze,
    [0,:DEFIANT,nil,"Verde"].freeze,
  ].freeze
  OGERPON={before:[20,[:IVYCUDGEL,:SLAM,:GROWTH,:VINEWHIP].freeze].freeze,
           after:[70,[:IVYCUDGEL,:LOWKICK,:SLAM,:GRASSYTERRAIN].freeze].freeze}.freeze
  DUELS={
    kieran:{
      before:[
        [:SHIFTRY,33,:CHLOROPHYLL,[:BULLETSEED,:FAKEOUT,:PAYBACK,:AERIALACE].freeze,nil].freeze,
        [:YANMEGA,37,:TINTEDLENS,[:AIRCUTTER,:QUICKATTACK,:ANCIENTPOWER,:BUGBUZZ].freeze,nil].freeze,
        [:DIPPLIN,36,:SUPERSWEETSYRUP,[:SYRUPBOMB,:DOUBLEHIT,:DRAGONBREATH,:DEFENSECURL].freeze,nil].freeze,
        [:PROBOPASS,33,:STURDY,[:POWERGEM,:ROCKTOMB,:ROCKBLAST,:SPARK].freeze,nil].freeze,
        [:POLIWRATH,38,:WATERABSORB,[:BRICKBREAK,:BELLYDRUM,:LIQUIDATION,:ICEPUNCH].freeze,nil].freeze,
        [:GLISCOR,37,:HYPERCUTTER,[:AERIALACE,:BULLDOZE,:POISONTAIL,:HARDEN].freeze,nil].freeze,
      ].freeze,
      after:[
        [:SHIFTRY,71,:WINDRIDER,[:FAKEOUT,:TAILWIND,:LEAFBLADE,:DARKPULSE].freeze,:FOCUSSASH].freeze,
        [:YANMEGA,72,:TINTEDLENS,[:BUGBUZZ,:AIRSLASH,:ANCIENTPOWER,:PSYCHIC].freeze,:KEEBERRY].freeze,
        [:DIPPLIN,72,:SUPERSWEETSYRUP,[:SYRUPBOMB,:DOUBLEHIT,:DRAGONPULSE,:ENERGYBALL].freeze,:LEFTOVERS].freeze,
        [:PROBOPASS,71,:STURDY,[:POWERGEM,:BODYPRESS,:ZAPCANNON,:FLASHCANNON].freeze,:PETAYABERRY].freeze,
        [:POLIWRATH,72,:WATERABSORB,[:CLOSECOMBAT,:BELLYDRUM,:LIQUIDATION,:ICEPUNCH].freeze,:SITRUSBERRY].freeze,
        [:GLISCOR,76,:HYPERCUTTER,[:EARTHQUAKE,:ROCKTOMB,:DUALWINGBEAT,:XSCISSOR].freeze,:YACHEBERRY].freeze,
      ].freeze,
    }.freeze,
    carmine:{
      before:[
        [:MIGHTYENA,33,:INTIMIDATE,[:CRUNCH,:HOWL,:TAKEDOWN,:FIREFANG].freeze,nil].freeze,
        [:MORPEKO,33,:HUNGERSWITCH,[:AURAWHEEL,:SEEDBOMB,:TORMENT,:UPROAR].freeze,nil].freeze,
        [:LEAVANNY,34,:SWARM,[:XSCISSOR,:SLASH,:STRINGSHOT,:TRAILBLAZE].freeze,nil].freeze,
        [:NINETALES,34,:FLASHFIRE,[:INCINERATE,:SPITE,:EXTRASENSORY,:WILLOWISP].freeze,nil].freeze,
        [:SINISTCHA,35,:HOSPITALITY,[:MATCHAGOTCHA,:FOULPLAY,:SCALD,:STUNSPORE].freeze,nil].freeze,
      ].freeze,
      after:[
        [:MIGHTYENA,70,:INTIMIDATE,[:CRUNCH,:HOWL,:SUCKERPUNCH,:PLAYROUGH].freeze,nil].freeze,
        [:MORPEKO,71,:HUNGERSWITCH,[:AURAWHEEL,:LASHOUT,:THUNDERWAVE,:SEEDBOMB].freeze,:FOCUSSASH].freeze,
        [:LEAVANNY,72,:CHLOROPHYLL,[:LEAFBLADE,:XSCISSOR,:SWORDSDANCE,:FELLSTINGER].freeze,nil].freeze,
        [:NINETALES,72,:FLASHFIRE,[:FLAMETHROWER,:EXTRASENSORY,:WILLOWISP,:DISABLE].freeze,nil].freeze,
        [:SINISTCHA,74,:HOSPITALITY,[:MATCHAGOTCHA,:HEX,:STUNSPORE,:SCALD].freeze,:OCCABERRY].freeze,
      ].freeze,
    }.freeze,
  }.freeze
  CASH={kieran:{before:1672,after:5776}.freeze,carmine:{before:1960,after:4144}.freeze}.freeze
  @active=false

  def self.state(global)
    data=A.current_state(global)[KEY] || EMPTY
    valid=data.is_a?(Hash) && data.keys.sort==[:mask,:personal_id,:step] && STEPS.include?(data[:step]) &&
          (0..4).include?(data[:mask]) && (data[:personal_id].nil? || data[:personal_id].is_a?(Integer))
    raise ArgumentError,"Invalid Teal Mask ending checkpoint" unless valid
    data
  end

  def self.place?(kind,map,event,id,hero)
    return M.place?(:ogerpon,map,event,id,hero) if kind==:ogerpon
    return S::S.owner?(map,event,id,hero) if kind==:farewell
    row=BLUE_PALDEA_KITAKAMI_ENDING[kind]
    return false unless row && map && hero
    n,xy,label=row
    map.map_id==n && [hero.x,hero.y]==xy && C::D::F.owner?(map,event,id,label)
  end

  def self.ready?(global,bag)
    M.ready?(global,bag) && M.state(global)[:step]==:all
  end

  def self.progress(kind,global:,map:,event:,id:,hero:,bag:,still_here:,present:)
    return :wrong_owner unless still_here.call && place?(kind,map,event,id,hero)
    return :locked unless ready?(global,bag)
    prior=A.current_state(global)
    old=state(global)
    if kind==:apology && old[:step]==:awaiting_mossui
      return :declined unless present.call(kind)==true
      return :wrong_owner unless still_here.call && place?(kind,map,event,id,hero)
      return C.commit_for(KEY,global,prior,old.merge(step: :apology).freeze) ? :apology : :unfinished
    elsif kind==:farewell && old[:step]==:farewell && old[:personal_id].is_a?(Integer) && old[:mask]==4
      return :declined unless present.call(kind)==true
      return :wrong_owner unless still_here.call && place?(kind,map,event,id,hero) && A.current_state(global)==prior
      global.instance_variable_set(A::STORE,prior.merge(KEY=>old.merge(step: :ended).freeze,CREDIT=>true).freeze)
      return :ended
    end
    :locked
  end

  def self.duel(kind,global:,map:,event:,id:,hero:,bag:,still_here:,player:,battle:)
    return :wrong_owner unless still_here.call && place?(kind,map,event,id,hero)
    return :locked unless ready?(global,bag) && player && player.party.any?(&:able?)
    return :busy if @active
    old=state(global)
    next_step=({kieran: :duel,carmine: :farewell})[kind]
    return :locked unless next_step && old[:step]==({kieran: :apology,carmine: :caught})[kind]
    return :locked if kind==:carmine && old[:personal_id].nil?
    @active=true
    before=A.current_state(global)
    begin
      profile=C::D::G.base_ending?(global) ? :after : :before
      money=player.money
      outcome=battle.call(kind,profile,DUELS.fetch(kind).fetch(profile))
      return :unfinished unless [1,2].include?(outcome) && still_here.call && A.current_state(global)==before
      if outcome==2
        player.heal_party if player.party.none?(&:able?)
        return :lost
      end
      begin
        player.money=money+CASH.fetch(kind).fetch(profile)
        return next_step if C.commit_for(KEY,global,before,old.merge(step:next_step).freeze)
      rescue StandardError
        player.money=money
        raise
      end
      player.money=money
      :unfinished
    ensure
      @active=false
    end
  end

  def self.ogerpon(global:,map:,event:,id:,hero:,bag:,still_here:,player:,battle:,present:,capture:)
    return :wrong_owner unless still_here.call && place?(:ogerpon,map,event,id,hero)
    return :locked unless ready?(global,bag) && player
    return :busy if @active
    old=state(global)
    return :locked unless [:duel,:ogerpon].include?(old[:step])
    profile=C::D::G.base_ending?(global) ? :after : :before
    @active=true
    begin
      while old[:mask]<ORDER.length
        return :need_party unless player.party.any?(&:able?)
        before=A.current_state(global)
        outcome=battle.call(profile,ORDER.fetch(old[:mask]))
        return :unfinished unless [1,2].include?(outcome) && still_here.call && place?(:ogerpon,map,event,id,hero) &&
                                  A.current_state(global)==before
        if outcome==2
          player.heal_party if player.party.none?(&:able?)
          return :lost
        end
        old=old.merge(step: :ogerpon,mask:old[:mask]+1).freeze
        return :unfinished unless C.commit_for(KEY,global,before,old)
      end
      before=A.current_state(global)
      return :declined unless present.call==true
      return :wrong_owner unless still_here.call && place?(:ogerpon,map,event,id,hero) && A.current_state(global)==before
      captured=capture.call(profile)
      return :no_space unless captured.is_a?(Integer)
      return :unfinished unless still_here.call && place?(:ogerpon,map,event,id,hero) && state(global)==old
      a_current=A.current_state(global)
      C.commit_for(KEY,global,a_current,old.merge(step: :caught,personal_id:captured).freeze) ? :caught : :unfinished
    ensure
      @active=false
    end
  end

  def self.battle_mask(profile,data)
    form,ability,item,label=data
    level,moves=OGERPON.fetch(profile)
    return nil unless Battle.method_defined?(:pbCanTerastallize?) && defined?(GameData::Type)
    C.wild_partnership(profile,:OGERPON,level,ability,moves,gender:1,iv:nil,item:item,form:form,
      partner_battle:false,force_wild_tera:true,intro:"Ogerpon ergue a Máscara #{label}.")
  end

  def self.capture(profile)
    return nil if pbBoxesFull?
    level,moves=OGERPON.fetch(profile)
    mon=C.make_mon(:OGERPON,level,:DEFIANT,moves,nil,1,form:0)
    return nil unless mon && pbAddPokemon(mon)
    mon.personalID
  end

  def self.on_ogerpon(id,event)
    outcome=ogerpon(**C.live(id,event),player:$player,battle:method(:battle_mask),capture:method(:capture),
      present:-> {pbConfirmMessage("Ogerpon quer seguir viagem com você. Aceitar?")})
    pbMessage("Kieran aceita a escolha de Ogerpon. Carmine espera na Praça da Lealdade.") if outcome==:caught
    outcome
  end

  def self.on_actor(id,event,kind)
    ctx=C.live(id,event)
    if [:apology,:farewell].include?(kind)
      return progress(kind,**ctx,present:-> (step) {
        if step==:apology
          pbMessage("Moradora: Kieran nos contou a verdade. Ogerpon, sentimos muito pelo que aconteceu.")
          pbMessage("Carmine: Vamos levar Ogerpon de volta à gruta.")
        else
          pbMessage("Briar: O trabalho de campo acabou. Nosso grupo volta à Academia Blueberry.")
          pbMessage("A aventura da Máscara Verde em Kitakami chegou ao fim.")
        end
        true
      })
    end
    duel(kind,**ctx,player:$player,battle:-> (who,profile,roster) {
      if who==:kieran
        S.trainer_battle(profile,roster,version:4,prompt:"Kieran: Ainda quero batalhar antes que Ogerpon decida com quem viajar.")
      else
        PaldeaMossuiRuntime.battle(profile,roster,version:2,prompt:"Carmine: Vamos batalhar mais uma vez, para guardar uma boa lembrança da viagem.")
      end
    })
  end
end
