BLUE_PALDEA_BB_LOCATIONS={
  invitation:[8031,[19,14].freeze,"Paldea: Cyrano at the Academy [QA]".freeze].freeze,
  home:[8081,[35,35].freeze,"Paldea: Cyrano at the Blueberry dock [QA]".freeze].freeze,
  lacey:[8081,[32,34].freeze,"Paldea: Lacey at the Blueberry battle deck [QA]".freeze].freeze,
  terarium:[8081,[33,33].freeze,"Paldea: Blueberry Terarium reception [QA]".freeze].freeze,
  from_plaza:[8086,[30,19].freeze,"Paldea: Terarium Central Plaza return [QA]".freeze].freeze
}.freeze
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
    true
  end

  def self.live(id,event)
    {global:$PokemonGlobal,map:$game_map,event:event,id:id,hero:$game_player}
  end

  def self.invite?(id,event)
    unless defined?(PaldeaAndroidBlueberryAdmission) && PaldeaAndroidBlueberryAdmission.invitation_available?
      pbMessage("Cyrano: Ainda estamos preparando o intercâmbio.")
      return false
    end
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

  def self.battle(team,id,event)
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
      PaldeaAndroidBlueberryAdmission.with_opening_music(:lacey,trainer,id,event) do
        MapIDBlueberryFirstRoster.start(trainer,id,event) { TrainerBattle.start_core(trainer) }
      end
    ensure
      @native=false
      $game_temp.clear_battle_rules
    end
  end

  def self.lacey(id,event)
    result=challenge(**live(id,event),player:$player,battle:->(team) { battle(team,id,event) })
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

BLUE_PALDEA_BB_COASTAL_LOCATIONS={
  from_plaza:[8086,[29,19].freeze,"Paldea: Central Plaza to Coastal [QA]".freeze].freeze,
  return:[8083,[22,40].freeze,"Paldea: Coastal to Central Plaza [QA]".freeze].freeze,
  teacher:[8083,[24,43].freeze,"Paldea: Coastal first outdoor lesson [QA]".freeze].freeze
}.freeze
# First outdoor lesson: show a local Alolan form caught after enrolment in the class.
module PaldeaBlueberryCoastalClass
  B=PaldeaBlueberryOpening
  A=B::A
  F=B::F
  MAP=8083
  STATE="paldea.story.indigo_disk.coastal_class.v1".freeze
  ALOLAN=[:DIGLETT,:DUGTRIO,:GRIMER,:MUK,:EXEGGUTOR].freeze

  def self.open?(global,bag)
    B.completed_intro?(global) && B.phase(global)==:oriented && bag && bag.has?(B::CARD)
  end

  def self.place?(kind,map,event,id,hero)
    spec=BLUE_PALDEA_BB_COASTAL_LOCATIONS[kind]
    return false unless spec && map && hero
    mid,xy,label=spec
    map.map_id==mid && [hero.x,hero.y]==xy && F.owner?(map,event,id,label)
  end

  def self.lesson(global)
    state=A.current_state(global)[STATE]
    return nil if state.nil?
    raise ArgumentError,"Invalid Coastal class state" unless state.is_a?(Hash) &&
      state.keys.sort==[:completed,:enrolled_at,:existing] && [true,false].include?(state[:completed]) &&
      state[:enrolled_at].is_a?(Integer) && state[:enrolled_at]>0 && state[:existing].is_a?(Array) &&
      state[:existing].all? { |id| id.is_a?(Integer) }
    state
  end

  def self.qualifies?(mon,player,task)
    return false unless mon && !mon.egg? && mon.owner.id==player.id && mon.form==1 && ALOLAN.include?(mon.species)
    data=GameData::Species.get_species_form(mon.species,1)
    data && data.form==1 && mon.obtain_map==MAP && mon.obtain_method==0 && mon.timeReceived.to_i>=task.fetch(:enrolled_at) &&
      !task.fetch(:existing).include?(mon.personalID)
  end

  def self.interact(global:,map:,event:,id:,hero:,player:,bag:,now:,present:,still_here:)
    return :wrong_owner unless place?(:teacher,map,event,id,hero) && still_here.call
    return :locked unless open?(global,bag)
    return :invalid unless player && now.is_a?(Integer) && now>0
    prior=A.current_state(global)
    state=lesson(global)
    return :already_done if state && state[:completed]
    if state
      found=player.party.find { |mon| qualifies?(mon,player,state) }
      return :still_searching unless found
      return :declined unless present.call(:credit,found)==true
      target=state.merge(completed:true).freeze
    else
      return :declined unless present.call(:assignment,nil)==true
      existing=player.party.map(&:personalID).uniq.freeze
      target={completed:false,enrolled_at:now,existing:existing}.freeze
    end
    return :wrong_owner unless still_here.call && place?(:teacher,map,event,id,hero) && A.current_state(global)==prior
    global.instance_variable_set(A::STORE,prior.merge(STATE=>target).freeze)
    target[:completed] ? :credited : :assigned
  end

  def self.live(id,event)
    {global:$PokemonGlobal,map:$game_map,event:event,id:id,hero:$game_player,bag:$bag}
  end

  def self.transfer?(id,event,kind)
    here=$game_map
    [:from_plaza,:return].include?(kind) && place?(kind,here,event,id,$game_player) &&
      !$game_temp.in_battle && !$game_temp.player_transferring && (kind==:return || open?($PokemonGlobal,$bag))
  end

  def self.teacher(id,event)
    here=$game_map
    result=interact(**live(id,event),player:$player,now:Time.now.to_i,
      still_here:-> { $game_map.equal?(here) && !$game_temp.in_battle && !$game_temp.player_transferring },
      present:->(which,mon) {
        if which==:assignment
          pbMessage("Professor: Bem-vindo à aula de campo. Capture uma forma de Alola aqui no Bioma Costeiro e volte para me mostrar.")
        else
          pbMessage("Professor: Ótimo trabalho. Essa forma de Alola veio daqui do Terário. Aula concluída!")
        end
        true
      })
    pbMessage("Professor: Traga na sua equipe uma forma de Alola capturada aqui depois que a aula começou.") if result==:still_searching
    result
  end
end

BLUE_PALDEA_BB_PLAZA_STORY={
  carmine:[8086,[24, 23].freeze,"Paldea: Carmine at the Central Plaza court [QA]".freeze].freeze,
  drayton:[8086,[24, 24].freeze,"Paldea: Drayton at the Central Plaza court [QA]".freeze].freeze
}.freeze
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

  def self.battle(team,id,event)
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
      PaldeaAndroidBlueberryAdmission.with_opening_music(:carmine,trainer,id,event) do
        MapIDBlueberryFirstRoster.court(trainer,id,event) { TrainerBattle.start_core(trainer) }
      end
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
    result=challenge(**live(id,event),player:$player,battle:->(team) { battle(team,id,event) })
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

BLUE_PALDEA_BB_CAMPUS={
  deck:[8081,[33, 34].freeze,"Paldea: Blueberry campus reception [QA]".freeze].freeze,
  club_exit:[8088,[16, 19].freeze,"Paldea: League Club return to reception [QA]".freeze].freeze,
  club_drayton:[8088,[18, 18].freeze,"Paldea: Drayton introduces the League Club [QA]".freeze].freeze,
  support_terminal:[8088,[7, 14].freeze,"Paldea: Blueberry League Club support terminal [QA]".freeze].freeze,
  dorm_exit:[8089,[11, 13].freeze,"Paldea: Dormitory return to reception [QA]".freeze].freeze,
  bed:[8089,[7, 9].freeze,"Paldea: Blueberry student dormitory bed [QA]".freeze].freeze,
  cafeteria_exit:[8090,[18, 19].freeze,"Paldea: Cafeteria return to reception [QA]".freeze].freeze,
  cafeteria_drayton:[8090,[15, 11].freeze,"Paldea: Drayton welcomes new Blueberry League challenger [QA]".freeze].freeze,
  cafeteria_kieran:[8090,[20, 11].freeze,"Paldea: Kieran at the Blueberry League meeting [QA]".freeze].freeze,
  class_exit:[8091,[22, 18].freeze,"Paldea: Classroom 1-4 return to reception [QA]".freeze].freeze
}.freeze
# Drayton's physical club tutorial and cafeteria enrolment, with separate Blueberry points.
module PaldeaBlueberryCampus
  P=PaldeaBlueberryPlazaStory
  A=P::A
  F=P::F
  STATE="paldea.story.indigo_disk.campus.v1".freeze
  STEPS=[:absent,:club,:donated,:member].freeze
  INITIAL={step: :absent,bp:0}.freeze

  def self.state(global)
    row=A.current_state(global)[STATE]
    row=INITIAL if row.nil?
    raise ArgumentError,"Invalid Blueberry campus ledger" unless row.is_a?(Hash) &&
      row.keys.sort==[:bp,:step] && STEPS.include?(row[:step]) && row[:bp].is_a?(Integer) && row[:bp]>=0
    row
  end

  def self.place?(key,map,event,id,hero)
    spec=BLUE_PALDEA_BB_CAMPUS[key]
    return false unless spec && map && hero
    mid,xy,label=spec
    map.map_id==mid && [hero.x,hero.y]==xy && F.owner?(map,event,id,label)
  end

  def self.open?(global,bag)
    P.ready?(global,bag) && P.won?(global) && A.current_state(global)[P::INVITE]==true
  end

  def self.perform(key,global:,map:,event:,id:,hero:,bag:,still_here:,confirm:)
    return :wrong_owner unless place?(key,map,event,id,hero) && still_here.call
    return :locked unless open?(global,bag)
    before=A.current_state(global)
    old=state(global)
    case key
    when :club_drayton
      return :already_done unless old[:step]==:absent
      row={step: :club,bp:old[:bp]+200}
    when :support_terminal
      return :already_done if [:donated,:member].include?(old[:step])
      return :locked unless old[:step]==:club
      return :insufficient if old[:bp]<150
      row={step: :donated,bp:old[:bp]-150}
    when :cafeteria_drayton
      return :already_done if old[:step]==:member
      return :locked unless old[:step]==:donated
      row={step: :member,bp:old[:bp]}
    else return :locked
    end
    return :declined unless confirm.call(key)==true
    return :wrong_owner unless still_here.call && place?(key,map,event,id,hero) && before==A.current_state(global)
    global.instance_variable_set(A::STORE,before.merge(STATE=>row.freeze).freeze)
    row[:step]
  end

  def self.room_available?(place,global,bag)
    return false unless open?(global,bag)
    id={club:8088,dorm:8089,cafeteria:8090}[place]
    return false unless id && defined?(PaldeaAndroidPrivateCampaign) && PaldeaIntegrated.approved?(id)
    case place
    when :club,:dorm then true
    when :cafeteria then [:donated,:member].include?(state(global)[:step])
    # The classroom scene belongs after the witnessed Blueberry Championship.
    else false
    end
  end

  def self.live(id,event)
    map=$game_map
    {global:$PokemonGlobal,map:map,event:event,id:id,hero:$game_player,bag:$bag,
     still_here:-> { $game_map.equal?(map) && !$game_temp.in_battle && !$game_temp.player_transferring }}
  end

  def self.escort?(id,event)
    return false unless defined?(PaldeaAndroidPrivateCampaign) && PaldeaIntegrated.approved?(8088)
    here=$game_map
    ctx=P.live(id,event)
    res=P.invite(**ctx,present:-> {
      pbConfirmMessage("Drayton: Que tal conhecer a sala do Clube da Liga? Posso levar você.")
    })
    ready=ctx.fetch(:still_here).call && $game_map.equal?(here)
    ready && (res==:recorded || (res==:already_done && state($PokemonGlobal)[:step]==:absent))
  end

  def self.choose(id,event)
    @selected=nil
    ctx=live(id,event)
    return unless ctx[:still_here].call && place?(:deck,ctx[:map],event,id,ctx[:hero])
    places=[:club,:dorm,:cafeteria].select { |key| room_available?(key,ctx[:global],ctx[:bag]) }
    if places.empty?
      pbMessage("Recepção: Fale com a Carmine e o Drayton na Praça Central primeiro.")
      return
    end
    labels={club:"Clube da Liga",dorm:"Dormitório",cafeteria:"Cafeteria"}
    choice=pbMessage("Recepção: Qual sala você quer visitar?",places.map { |key| labels.fetch(key) }+["Cancelar"],places.length+1)
    if ctx[:still_here].call && place?(:deck,ctx[:map],event,id,ctx[:hero]) &&
      choice.is_a?(Integer) && choice>=0 && choice<places.length
      @selected=[places[choice],ctx[:map],event,id,ctx[:hero]].freeze
    end
  end

  def self.destination?(id,event,key)
    ctx=live(id,event)
    if @selected && @selected[0]==key
      picked=@selected
      @selected=nil
      return false unless picked[1].equal?(ctx[:map]) && picked[2].equal?(event) &&
        picked[3]==id && picked[4].equal?(ctx[:hero])
      ctx[:still_here].call && place?(:deck,ctx[:map],event,id,ctx[:hero]) && room_available?(key,ctx[:global],ctx[:bag])
    else false
    end
  end

  def self.return?(id,event,key)
    ctx=live(id,event)
    [:club_exit,:dorm_exit,:cafeteria_exit,:class_exit].include?(key) && ctx[:still_here].call &&
      place?(key,ctx[:map],event,id,ctx[:hero])
  end

  def self.scene(id,event,key)
    if key==:cafeteria_kieran
      ctx=live(id,event)
      return :wrong_owner unless ctx[:still_here].call && place?(key,ctx[:map],event,id,ctx[:hero])
      return :locked unless room_available?(:cafeteria,ctx[:global],ctx[:bag])
      line=state(ctx[:global])[:step]==:member ? "Kieran: Vou te esperar como campeão." : "Kieran: O Drayton tem algo para dizer."
      pbMessage(line)
      return :spoke
    end
    result=perform(key,**live(id,event),confirm:-> (which) {
      case which
      when :club_drayton
        pbMessage("Drayton: A Liga usa Pontos Blueberry. Vou dar 200 BP para você conhecer o quadro de apoio do clube.")
        true
      when :support_terminal
        pbConfirmMessage("Apoiar o Clube de Beisebol com 150 BP?")
      when :cafeteria_drayton
        pbMessage("Drayton apresenta você aos líderes da Liga e ao campeão, Kieran. Seu cadastro de desafiante foi aprovado.")
        true
      else false
      end
    })
    pbMessage("Contribuição registrada. Drayton espera por você na cafeteria.") if result==:donated
    pbMessage("Veja o quadro de apoio do clube antes de falar com Drayton aqui.") if key==:cafeteria_drayton && result==:locked
    result
  end

  def self.rest(id,event)
    ctx=live(id,event)
    return false unless ctx[:still_here].call && place?(:bed,ctx[:map],event,id,ctx[:hero]) &&
                        room_available?(:dorm,ctx[:global],ctx[:bag]) && $player
    return false unless pbConfirmMessage("Descansar e recuperar sua equipe?") && ctx[:still_here].call &&
      place?(:bed,ctx[:map],event,id,ctx[:hero]) && room_available?(:dorm,ctx[:global],ctx[:bag])
    $player.heal_party
    pbMessage("Sua equipe descansou.")
    true
  end
end
