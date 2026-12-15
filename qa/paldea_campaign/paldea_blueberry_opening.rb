# Indigo Disk beginning: verified physical transfer, first double battle and Terarium tour.
module PaldeaBlueberryOpening
  G=PaldeaExpansionGate
  A=G::A
  F=G::H::F
  STATE="paldea.story.indigo_disk.first_exchange.v1".freeze
  CARD=:PALDEA_INDIGO_STYLE_CARD
  TRAINER=:PALDEA_QA_LACEY
  OWNER="BluePaldeaFirstLacey".freeze
  PHASES=[:invited,:lacey_won,:lacey_lost,:oriented].freeze
  CASH=5184
  TEAM=[
    [:PLUSLE,70,:LIGHTNINGROD,[:DISCHARGE,:ALLURINGVOICE,:GRASSKNOT].freeze,0,nil].freeze,
    [:MINUN,70,:VOLTABSORB,[:DISCHARGE,:HELPINGHAND,:SWIFT].freeze,1,nil].freeze,
    [:EXCADRILL,72,:MOLDBREAKER,[:HIGHHORSEPOWER,:IRONHEAD,:XSCISSOR,:ROCKSLIDE].freeze,0,:FAIRY].freeze,
  ].freeze

  def self.phase(global)
    value=A.current_state(global)[STATE]
    raise ArgumentError,"Invalid Blueberry exchange stage" unless value.nil? || PHASES.include?(value)
    value
  end

  def self.place?(where,map,event,id,hero)
    spec=BLUE_PALDEA_BB_LOCATIONS[where]
    return false unless spec && map && hero
    mid,xy,label=spec
    map.map_id==mid && [hero.x,hero.y]==xy && F.owner?(map,event,id,label)
  end

  def self.completed_intro?(global)
    G.blueberry_story?(global) && [:lacey_won,:lacey_lost,:oriented].include?(phase(global))
  end

  def self.start(global:,map:,event:,id:,hero:,present:,still_here:)
    return :wrong_owner unless still_here.call && place?(:invitation,map,event,id,hero)
    return :locked unless G.blueberry_story?(global)
    prior=A.current_state(global)
    return :declined unless present.call==true
    return :wrong_owner unless still_here.call && place?(:invitation,map,event,id,hero) && A.current_state(global)==prior
    global.instance_variable_set(A::STORE,prior.merge(STATE=>:invited).freeze) unless phase(global)
    :travel
  end

  def self.challenge(global:,map:,event:,id:,hero:,player:,battle:)
    return :wrong_owner unless place?(:lacey,map,event,id,hero)
    return :locked unless G.blueberry_story?(global) && phase(global)
    return :already_done if completed_intro?(global)
    return :need_two unless player && player.party.count { |mon| mon.able? }>=2
    return :busy if @engaged
    prior, money=A.current_state(global),player.money
    @engaged=true
    begin
      result=battle.call(TEAM)
      next_phase={1=>:lacey_won,2=>:lacey_lost}[result]
      return :unfinished unless next_phase && prior==A.current_state(global)
      begin
        player.money=money+CASH if result==1
        global.instance_variable_set(A::STORE,prior.merge(STATE=>next_phase).freeze)
      rescue StandardError
        player.money=money if result==1
        return :unfinished
      end
      player.heal_party if result==2 && player.party.none? { |mon| mon.able? }
      next_phase
    ensure
      @engaged=false
    end
  end

  def self.register_card
    stock=GameData::Item.try_get(:ROTOMCATALOG) || GameData::Item.try_get(:TOWNMAP)
    return false unless stock && stock.is_key_item?
    item=GameData::Item.try_get(CARD)
    if !item
      GameData::Item.register(id:CARD,real_name:"Cartão de Estilo Índigo",real_name_plural:"Cartões de Estilo Índigo",
        real_description:"Cartão de estudante de intercâmbio da Academia Blueberry.",pocket:stock.pocket,
        price:0,consumable:false,show_quantity:false,flags:["KeyItem",OWNER])
      item=GameData::Item.try_get(CARD)
    end
    item && item.is_key_item? && item.pocket==stock.pocket && item.flags.include?(OWNER)
  end

  def self.orient(global:,map:,event:,id:,hero:,bag:,card_available:)
    return :wrong_owner unless place?(:terarium,map,event,id,hero)
    return :locked unless completed_intro?(global)
    return :already_done if phase(global)==:oriented && bag && bag.has?(CARD)
    return :pending_card unless card_available.call && bag
    if !bag.has?(CARD)
      return :pending_card unless bag.add(CARD)
    end
    rows=A.current_state(global)
    global.instance_variable_set(A::STORE,rows.merge(STATE=>:oriented).freeze)
    :oriented
  end

  def self.transfer?(which,global:,map:,event:,id:,hero:,bag:)
    return false unless [:home,:from_plaza].include?(which) && place?(which,map,event,id,hero)
    return false unless G.blueberry_story?(global) && phase(global)
    which==:home || (phase(global)==:oriented && bag && bag.has?(CARD))
  end

  def self.live(id,event)
    {global:$PokemonGlobal,map:$game_map,event:event,id:id,hero:$game_player}
  end

  def self.invite?(id,event)
    here=$game_map
    result=start(**live(id,event),present:-> {
      pbConfirmMessage("Cyrano: Quer ir comigo para o intercâmbio na Academia Blueberry?")
    },still_here:-> { $game_map.equal?(here) && !$game_temp.in_battle && !$game_temp.player_transferring })
    pbMessage("Cyrano: O intercâmbio começa após o final de Paldea e o final de Kitakami.") if result==:locked
    result==:travel
  end

  module FirstDiamondTera
    def pbRegisterEnemySpecialAction(index)
      result=super
      return result unless PaldeaBlueberryOpening.terastallize_now? && index.odd?
      actor=@battle.battlers[index]
      if actor && actor.species==:EXCADRILL && actor.tera_type==:FAIRY
        if @battle.pbCanTerastallize?(index) && !@battle.pbRegisteredTerastallize?(index)
          @battle.pbRegisterTerastallize(index)
        end
      elsif @battle.pbRegisteredTerastallize?(index)
        @battle.pbUnregisterTerastallize(index)
      end
      result
    end
  end

  def self.terastallize_now?; @native==true; end

  def self.battle(team)
    return nil if BattleCreationHelperMethods.skip_battle? || !$game_temp.battle_rules.empty?
    return nil unless GameData::Item.exists?(:TERAORB) &&
                      Battle::AI.method_defined?(:pbRegisterEnemySpecialAction) &&
                      Battle.method_defined?(:pbCanTerastallize?)
    kind=GameData::TrainerType.try_get(TRAINER)
    return nil if kind && !kind.flags.include?(OWNER)
    if !kind
      return nil unless pbResolveBitmap("Graphics/Trainers/#{TRAINER}") &&
                        pbResolveBitmap("Graphics/Characters/trainer_#{TRAINER}")
      GameData::TrainerType.register(id:TRAINER,real_name:"Treinadora Pokémon",gender:1,
                                     base_money:72,skill_level:70,flags:[OWNER])
    end
    party=team.map do |species,level,ability,moves,gender,tera|
      return nil unless GameData::Species.exists?(species) && GameData::Ability.exists?(ability) &&
                        moves.all? { |id| GameData::Move.exists?(id) }
      {species:species,level:level,ability:ability,moves:moves.dup,gender:gender,
       no_tera:tera.nil?,tera_type:tera}
    end
    trainer=GameData::Trainer.new(id:[TRAINER,"Lacey",0],trainer_type:TRAINER,real_name:"Lacey",version:0,
                                  items:[:TERAORB],pokemon:party).to_trainer
    return nil unless trainer.party.length==team.length
    trainer.party.zip(team).each do |mon,(species,level,ability,_,_,tera)|
      return nil unless mon.species==species && mon.level==level
      mon.ability=ability
      return nil unless mon.ability_id==ability && (!tera || mon.tera_type==tera)
    end
    Battle::AI.prepend(FirstDiamondTera) unless Battle::AI.ancestors.include?(FirstDiamondTera)
    pbMessage("Lacey: Boas-vindas! Aqui na Blueberry, a gente costuma batalhar em duplas.")
    begin
      %w[double canLose cannotRun noPartner noMoney].each { |rule| setBattleRule(rule) }
      setBattleRule("outcomeVar",0)
      @native=true
      TrainerBattle.start_core(trainer)
    ensure
      @native=false
      $game_temp.clear_battle_rules
    end
  end

  def self.lacey(id,event)
    result=challenge(**live(id,event),player:$player,battle:method(:battle))
    case result
    when :need_two then pbMessage("Lacey: Traga pelo menos dois Pokémon capazes de batalhar.")
    when :lacey_won,:lacey_lost,:already_done
      pbMessage("Lacey: Agora posso apresentar o Terário. O acesso fica na recepção.")
    end
    result
  end

  def self.plaza?(id,event)
    result=orient(**live(id,event),bag:$bag,card_available:method(:register_card))
    if result==:oriented
      pbMessage("Cyrano: Seu Cartão de Estilo Índigo. Agora já pode visitar o Terário.")
    elsif result==:locked
      pbMessage("Recepção: Encontre a Lacey na plataforma antes de entrar no Terário.")
    end
    [:oriented,:already_done].include?(result)
  end

  def self.leave?(id,event,which)
    transfer?(which,**live(id,event),bag:$bag)
  end
end

PaldeaBlueberryOpening.register_card if defined?(GameData::Item)
