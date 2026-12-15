# Battle on the approved Central Plaza court after genuine Coastal class credit.
module PaldeaBlueberryPlazaStory
  C=PaldeaBlueberryCoastalClass
  A=C::A
  F=C::F
  WIN="paldea.story.indigo_disk.central_plaza.v1".freeze
  INVITE="paldea.story.indigo_disk.drayton_intro.v1".freeze
  CASH=6000
  TRAINER=:PALDEA_QA_BB_CARMINE
  OWNER="BluePaldeaCentralPlazaCarmine".freeze
  TEAM=[
    [:MIGHTYENA,74,:INTIMIDATE,[:CRUNCH,:HOWL,:SUPERFANG,:SUCKERPUNCH].freeze,nil,nil,1].freeze,
    [:TOUCANNON,74,:SHEERFORCE,[:BEAKBLAST,:THROATCHOP,:FLAMECHARGE,:DUALWINGBEAT].freeze,nil,nil,1].freeze,
    [:SCRAFTY,74,:INTIMIDATE,[:BRICKBREAK,:CRUNCH,:ICEPUNCH,:BULKUP].freeze,nil,nil,1].freeze,
    [:SINISTCHA,75,:HOSPITALITY,[:MATCHAGOTCHA,:HEX,:STUNSPORE,:SCALD].freeze,:OCCABERRY,:GRASS,nil].freeze,
  ].freeze

  def self.place?(scene,map,event,id,hero)
    row=BLUE_PALDEA_BB_PLAZA_STORY[scene]
    return false unless row && map && hero
    mid,stance,label=row
    map.map_id==mid && [hero.x,hero.y]==stance && F.owner?(map,event,id,label)
  end

  def self.ready?(global,bag)
    C.open?(global,bag) && C.lesson(global)&.fetch(:completed)==true
  end

  def self.won?(global); A.current_state(global)[WIN]==true; end

  def self.challenge(global:,map:,event:,id:,hero:,bag:,player:,still_here:,battle:)
    return :wrong_owner unless still_here.call && place?(:carmine,map,event,id,hero)
    return :locked unless ready?(global,bag)
    return :already_done if won?(global)
    return :need_two unless player && player.party.count { |mon| mon.able? }>=2
    return :busy if @engaged
    before,money=A.current_state(global),player.money
    @engaged=true
    begin
      outcome=battle.call(TEAM)
      return :unfinished unless [1,2].include?(outcome) && before==A.current_state(global) &&
                                still_here.call && place?(:carmine,map,event,id,hero)
      if outcome==2
        player.heal_party if player.party.none? { |mon| mon.able? }
        return :lost
      end
      begin
        player.money=money+CASH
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

  def self.invite(global:,map:,event:,id:,hero:,bag:,still_here:,present:)
    return :wrong_owner unless still_here.call && place?(:drayton,map,event,id,hero)
    return :locked unless ready?(global,bag) && won?(global)
    before=A.current_state(global)
    return :already_done if before[INVITE]==true
    return :declined unless present.call==true
    return :wrong_owner unless still_here.call && place?(:drayton,map,event,id,hero) && before==A.current_state(global)
    global.instance_variable_set(A::STORE,before.merge(INVITE=>true).freeze)
    :recorded
  end

  module FirstCarmineTera
    def pbRegisterEnemySpecialAction(index)
      result=super
      return result unless PaldeaBlueberryPlazaStory.tera_now? && index.odd?
      actor=@battle.battlers[index]
      if actor && actor.species==:SINISTCHA && actor.tera_type==:GRASS
        if @battle.pbCanTerastallize?(index) && !@battle.pbRegisteredTerastallize?(index)
          @battle.pbRegisterTerastallize(index)
        end
      elsif @battle.pbRegisteredTerastallize?(index)
        @battle.pbUnregisterTerastallize(index)
      end
      result
    end
  end

  def self.tera_now?; @native==true; end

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
                                     base_money:80,skill_level:80,flags:[OWNER])
    end
    party=team.map do |species,level,ability,moves,item,tera,gender|
      return nil unless GameData::Species.exists?(species) && GameData::Ability.exists?(ability) &&
                        moves.all? { |id| GameData::Move.exists?(id) } && (!item || GameData::Item.exists?(item))
      spec={species:species,level:level,ability:ability,moves:moves.dup,no_tera:tera.nil?}
      spec[:gender]=gender unless gender.nil?
      spec[:item]=item if item
      spec[:tera_type]=tera if tera
      spec
    end
    trainer=GameData::Trainer.new(id:[TRAINER,"Carmine",0],trainer_type:TRAINER,real_name:"Carmine",
                                  version:0,items:[:TERAORB],pokemon:party).to_trainer
    return nil unless trainer.party.length==team.length
    trainer.party.zip(team).each do |mon,(species,level,ability,moves,item,tera,_gender)|
      return nil unless mon.species==species && mon.level==level
      mon.ability=ability
      return nil unless mon.ability_id==ability && (!tera || mon.tera_type==tera) &&
                        mon.item_id==item && mon.moves.map(&:id)==moves
    end
    Battle::AI.prepend(FirstCarmineTera) unless Battle::AI.ancestors.include?(FirstCarmineTera)
    pbMessage("Carmine: Agora que você já conheceu o Terário, que tal uma batalha em duplas?")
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

  def self.live(id,event)
    here=$game_map
    {global:$PokemonGlobal,map:here,event:event,id:id,hero:$game_player,bag:$bag,
     still_here:-> { $game_map.equal?(here) && !$game_temp.in_battle && !$game_temp.player_transferring }}
  end

  def self.carmine(id,event)
    result=challenge(**live(id,event),player:$player,battle:method(:battle))
    case result
    when :locked then pbMessage("Carmine: Termine a aula de campo no Bioma Costeiro. Depois a gente conversa.")
    when :need_two then pbMessage("Carmine: Você precisa ter dois Pokémon em condições de batalhar.")
    when :won,:already_done then pbMessage("Carmine: O Drayton quer falar com você sobre a Liga Blueberry.")
    when :lost then pbMessage("Carmine: Quando quiser, podemos tentar de novo.")
    end
    result
  end

  def self.drayton(id,event)
    result=invite(**live(id,event),present:-> {
      pbMessage("Drayton: Hoje o campeão da Liga Blueberry é o Kieran. Vamos conversar sobre a Liga na cafeteria.")
      true
    })
    pbMessage("Drayton: Por enquanto vá falar com a Carmine.") if result==:locked
    result
  end
end
