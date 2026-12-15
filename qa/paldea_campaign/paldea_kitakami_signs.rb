# First Kieran battle and the two initial fieldwork photos; the final sign remains locked.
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
