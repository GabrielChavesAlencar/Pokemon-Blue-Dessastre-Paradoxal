# Surveyed event stances from the local Coastal swim, court and duel archives.
BLUE_PALDEA_COASTAL_SWIM={
  shore:[[21,38],[21,39],"Paldea: Coastal Surf shore [QA]"],
  island:[[10,15],[10,16],"Paldea: Coastal Surf island [QA]"]
}.freeze
BLUE_PALDEA_COASTAL_SWIM_CLIMB_BANK=[[14,16],[14,17],"Paldea: Coastal Plaza east bank Surf [QA]"].freeze
BLUE_PALDEA_COASTAL_CLIFF="Paldea: Coastal Plaza climb [QA]".freeze
BLUE_PALDEA_BB_LACEY_TRIAL={
  reception:[8083,[11,22],"Paldea: Coastal Plaza trial reception [QA]"],
  lacey:[8083,[11,20],"Paldea: Coastal Plaza Lacey [QA]"]
}.freeze
BLUE_PALDEA_BB_LEAGUE={lacey:BLUE_PALDEA_BB_LACEY_TRIAL.fetch(:lacey)}.freeze

module PaldeaBlueberryCoastalSwim
  P=PaldeaBlueberryCampus
  F=P::F
  MID=8083
  TILE=387

  def self.controlled_surface?(map,hero,factory)
    return false unless defined?(BLUE_PALDEA_COASTAL_SWIM) && map && hero &&
                        factory && map.map_id==MID
    x,y=factory.getFacingCoords(hero.x,hero.y,hero.direction)
    x.is_a?(Integer) && y.is_a?(Integer) && map.valid?(x,y) && map.data[x,y,0]==TILE
  end

  def self.native_launch_allowed?
    !controlled_surface?($game_map,$game_player,$map_factory) || @launch_armed==true
  end

  # Vanilla Surf (including invocation via a different region's badge or move)
  # must not open this exact owned water tile ahead of its actual Titan receipt.
  module ScopedEngineLaunch
    private

    def pbSurf(*args,&block)
      return false if PaldeaBlueberryCoastalSwim.controlled_surface?($game_map,$game_player,$map_factory)
      super
    end

    def pbStartSurfing(*args,&block)
      return false unless PaldeaBlueberryCoastalSwim.native_launch_allowed?
      super
    end
  end
  def self.permitted?(kind,map,event,id,hero,global:,bag:,swim_earned:,facing:,free:)
    spots=defined?(BLUE_PALDEA_COASTAL_SWIM) ? BLUE_PALDEA_COASTAL_SWIM : {}
    row=spots[kind]
    if kind==:court_bank && defined?(BLUE_PALDEA_COASTAL_SWIM_CLIMB_BANK)
      row=BLUE_PALDEA_COASTAL_SWIM_CLIMB_BANK
    end
    return false unless row && map && hero && map.map_id==MID &&
      free && swim_earned && P.open?(global,bag) && P.state(global)[:step]==:member
    tile,stance,label=row
    [hero.x,hero.y]==stance && facing==tile && F.owner?(map,event,id,label)
  end

  def self.launch(id,event,kind)
    map=$game_map
    hero=$game_player
    return false unless map && hero && $game_temp && $PokemonGlobal && $bag && $map_factory
    earned=defined?(PaldeaLegendsTrail) && PaldeaLegendsTrail.swim_receipt?($PokemonGlobal)
    face=$map_factory.getFacingCoords(hero.x,hero.y,hero.direction)
    free=!$game_temp.in_battle && !$game_temp.player_transferring &&
      !$PokemonGlobal.surfing && hero.can_ride_vehicle_with_follower? &&
      !map.metadata&.always_bicycle && hero.pbFacingTerrainTag.can_surf_freely
    return false unless permitted?(kind,map,event,id,hero,global:$PokemonGlobal,bag:$bag,
                                  swim_earned:earned,facing:face,free:free)
    return false if @launch_armed || !controlled_surface?(map,hero,$map_factory)
    @launch_armed=true
    begin
      pbStartSurfing
    ensure
      @launch_armed=false
    end
    true
  end
end
Object.prepend(PaldeaBlueberryCoastalSwim::ScopedEngineLaunch) unless
  Object.ancestors.include?(PaldeaBlueberryCoastalSwim::ScopedEngineLaunch)

module PaldeaBlueberryLaceyTrial
  C=PaldeaBlueberryCampus
  A=C::A
  COST=50
  KEY="paldea.story.indigo_disk.lacey.quiz.v1".freeze
  COUNT=5
  NEW={question:0,paid:false}.freeze
  ANSWERS=[:cheeks,:eyes,:signed_cup,:pink_minior,:belly].freeze

  def self.state(global)
    log=(A.current_state(global)[KEY].nil? ? NEW : A.current_state(global)[KEY])
    unless log.is_a?(Hash) && log.keys.sort==[:paid,:question] &&
           log[:question].is_a?(Integer) && (0..COUNT).cover?(log[:question]) &&
           [true,false].include?(log[:paid]) && (log[:paid] || log[:question]==0)
      raise ArgumentError,"Invalid Lacey quiz receipt"
    end
    log
  end

  def self.member?(global,bag)
    C.open?(global,bag) && C.state(global)[:step]==:member
  end

  def self.valid_scene?(kind,ctx)
    rows=defined?(BLUE_PALDEA_BB_LACEY_TRIAL) ? BLUE_PALDEA_BB_LACEY_TRIAL : {}
    row=rows[kind]
    map,event,id,hero,still_here=ctx.values_at(:map,:event,:id,:hero,:still_here)
    return false unless row && map && hero && still_here && still_here.call
    mid,xy,label=row
    map.map_id==mid && [hero.x,hero.y]==xy && C::F.owner?(map,event,id,label)
  end

  def self.enrol(ctx,confirm:)
    global,bag=ctx.values_at(:global,:bag)
    return :wrong_owner unless valid_scene?(:reception,ctx)
    return :locked unless member?(global,bag)
    before=A.current_state(global)
    quiz=state(global)
    return :already_paid if quiz[:paid]
    purse=C.state(global)
    return :insufficient if purse[:bp]<COST
    return :declined unless confirm.call==true
    return :stale unless valid_scene?(:reception,ctx) && member?(global,bag) && A.current_state(global)==before
    global.instance_variable_set(A::STORE,before.merge(
      C::STATE=>purse.merge(bp:purse[:bp]-COST).freeze,KEY=>quiz.merge(paid:true).freeze).freeze)
    :paid
  end

  def self.answer(ctx,given:)
    global,bag=ctx.values_at(:global,:bag)
    return :wrong_owner unless valid_scene?(:lacey,ctx)
    return :locked unless member?(global,bag)
    before=A.current_state(global)
    log=state(global)
    return :locked unless log[:paid]
    question=log[:question]
    return :already_cleared if question==COUNT
    entry=given.call(question)
    return :paused if entry.nil?
    return :stale unless valid_scene?(:lacey,ctx) && member?(global,bag) && A.current_state(global)==before
    return :incorrect unless entry==ANSWERS.fetch(question)
    global.instance_variable_set(A::STORE,before.merge(KEY=>log.merge(question:question+1).freeze).freeze)
    question+1==COUNT ? :cleared : :next
  end

  # Trial completion alone does not win an Elite battle or grant entry to the Championship.
  def self.cleared?(global,bag)
    member?(global,bag) && state(global)[:question]==COUNT
  end
end

module PaldeaBlueberryCoastalCourt
  P=PaldeaBlueberryCampus
  F=P::F
  Q=PaldeaBlueberryLaceyTrial
  MAP=8083
  TILE=384
  CLIFF=[14,20].freeze
  NORTH=[14,19].freeze
  SOUTH=[14,21].freeze
  FACINGS={NORTH=>2,SOUTH=>8}.freeze
  CARDS=[
    ["Onde Pikachu acumula a eletricidade?",[["Cauda",:tail],["Bochechas",:cheeks],["Orelhas",:ears]]],
    ["Que parte de Venonat funciona como radar?",[["Antenas",:antennae],["Patas",:feet],["Olhos",:eyes]]],
    ["Qual Sinistea tem o selo da Forma Autêntica?",
      [["Esquerda",:left],["Direita",:right],["A do meio",:signed_cup]]],
    ["Onde ficou o Minior rosa que apareceu primeiro?",[["À esquerda",:left],["No meio",:center],["À direita",:pink_minior]]],
    ["Em que parte do Granbull Lacey apoia a cabeça?",[["Na barriga",:belly],["Na pata",:paw],["No focinho",:snout]]],
  ].map { |q,l| [q.freeze,l.map(&:freeze).freeze].freeze }.freeze

  def self.destination(map,event,id,hero,global:,bag:,earned:,free:)
    return nil unless map && hero && map.map_id==MAP && earned && free &&
                      Q.member?(global,bag) && defined?(BLUE_PALDEA_COASTAL_CLIFF)
    from=[hero.x,hero.y]
    return nil unless FACINGS[from]==hero.direction && F.owner?(map,event,id,BLUE_PALDEA_COASTAL_CLIFF)
    to=from==NORTH ? SOUTH : NORTH
    return nil unless map.valid?(*to) && map.data[CLIFF[0],CLIFF[1],0]==TILE &&
                      map.data[to[0],to[1],0]==385 &&
                      map.events.values.none? { |other| other.at_coordinate?(*to) }
    to
  end

  def self.climb(id,event)
    map=$game_map
    hero=$game_player
    return false unless map && hero && $game_temp && $PokemonGlobal && $bag
    earned=defined?(PaldeaLegendsTrail) && PaldeaLegendsTrail.titan_receipt?($PokemonGlobal,:dragon)
    free=!$PokemonGlobal.surfing && !$PokemonGlobal.bicycle &&
          !$game_temp.in_battle && !$game_temp.player_transferring &&
          !hero.moving? && !hero.jumping?
    target=destination(map,event,id,hero,global:$PokemonGlobal,bag:$bag,earned:earned,free:free)
    return false unless target
    return false unless hero.jumpForward(2)
    $game_map.equal?(map) && [hero.x,hero.y]==target
  end

  def self.reception(id,event)
    result=Q.enrol(P.live(id,event),confirm:-> {pbConfirmMessage("Inscrição no desafio da Lacey por 50 BP?")})
    pbMessage("Inscrição confirmada. Lacey está na quadra.") if result==:paid || result==:already_paid
    pbMessage("A inscrição custa 50 BP.") if result==:insufficient
    result
  end

  def self.pick(question)
    prompt,choices=CARDS.fetch(question)
    if question==2
      pbMessage("Observe a base das três xícaras: lisa • com uma marca • lisa.")
    elsif question==3
      pbMessage("Os Minior aparecem nesta ordem: rosa, azul e verde.")
      pbMessage("Eles se cruzam! Agora você enxerga azul, verde e rosa.")
    end
    selected=pbMessage(prompt,choices.map(&:first)+["Cancelar"],choices.length+1)
    return nil unless selected.is_a?(Integer) && selected>=0 && selected<choices.length
    choices[selected][1]
  end

  def self.lacey(id,event)
    ctx=P.live(id,event)
    return :wrong_owner unless Q.valid_scene?(:lacey,ctx)
    if Q.cleared?($PokemonGlobal,$bag)
      pbMessage("Lacey: Você acertou todas. Vamos guardar a batalha da Liga para a próxima etapa.")
      return :battle_sealed
    end
    loop do
      result=Q.answer(ctx,given:method(:pick))
      next if result==:next
      pbMessage("Lacey: Pode tentar esta pergunta mais uma vez.") if result==:incorrect
      pbMessage("Desafio concluído. A batalha da Liga ainda não está disponível nesta versão.") if result==:cleared
      return result
    end
  end
end

module PaldeaBlueberryEliteRoster
  def self.mon(species,level,ability,moves,item,tera=nil,form=0,gender=nil)
    [species,level,ability,moves.freeze,item,tera,form,gender].freeze
  end
  TEAMS={
    crispin:[
      mon(:ROTOM,77,:LEVITATE,[:WILLOWISP,:OVERHEAT,:THUNDERBOLT,:HEX],:ROCKYHELMET,nil,1,2),
      mon(:TALONFLAME,77,:FLAMEBODY,[:SUNNYDAY,:BRAVEBIRD,:FLAREBLITZ,:ROOST],:FOCUSSASH,nil,0,0),
      mon(:EXEGGUTOR,78,:HARVEST,[:LEECHSEED,:PSYSHOCK,:PROTECT,:SOLARBEAM],:SITRUSBERRY,nil,0,0),
      mon(:CAMERUPT,78,:SOLIDROCK,[:EARTHPOWER,:HEATWAVE,:ANCIENTPOWER,:ZENHEADBUTT],:EXPERTBELT,nil,0,0),
      mon(:MAGMORTAR,78,:FLAMEBODY,[:PSYCHIC,:THUNDERBOLT,:HEATWAVE,:SUNNYDAY],:PASSHOBERRY,nil,0,0),
      mon(:BLAZIKEN,79,:SPEEDBOOST,[:STONEEDGE,:FOCUSBLAST,:TEMPERFLARE,:SHADOWCLAW],:ASSAULTVEST,:FIRE,0,0)
    ].freeze,
    amarys:[
      mon(:SKARMORY,78,:STURDY,[:STEALTHROCK,:WHIRLWIND,:BODYPRESS,:DUALWINGBEAT],:ROCKYHELMET,nil,0,1),
      mon(:DUGTRIO,78,:TANGLINGHAIR,[:EARTHQUAKE,:SUCKERPUNCH,:IRONHEAD,:STONEEDGE],:FOCUSSASH,nil,1,1),
      mon(:SCIZOR,79,:TECHNICIAN,[:BULLETPUNCH,:TRAILBLAZE,:POUNCE,:AERIALACE],:OCCABERRY,nil,0,1),
      mon(:REUNICLUS,79,:MAGICGUARD,[:TRICKROOM,:PROTECT,:ENERGYBALL,:PSYCHIC],:LEFTOVERS,nil,0,1),
      mon(:EMPOLEON,79,:TORRENT,[:ICEBEAM,:HYDROPUMP,:FLASHCANNON,:GRASSKNOT],:MYSTICWATER,nil,0,1),
      mon(:METAGROSS,80,:CLEARBODY,[:HARDPRESS,:ICEPUNCH,:ZENHEADBUTT,:BRICKBREAK],:EXPERTBELT,:STEEL,0,2)
    ].freeze,
    lacey:[
      mon(:WHIMSICOTT,78,:PRANKSTER,[:LIGHTSCREEN,:TAILWIND,:ENERGYBALL,:MOONBLAST],:FOCUSSASH,nil,0,1),
      mon(:GRANBULL,78,:INTIMIDATE,[:PLAYROUGH,:FIREPUNCH,:ICEPUNCH,:STOMPINGTANTRUM],:EXPERTBELT,nil,0,1),
      mon(:PRIMARINA,79,:LIQUIDVOICE,[:HYPERVOICE,:MOONBLAST,:ICEBEAM,:SHADOWBALL],:THROATSPRAY,nil,0,1),
      mon(:SLOWBRO,79,:QUICKDRAW,[:SHELLSIDEARM,:PSYCHIC,:FLAMETHROWER,:ICEBEAM],:SITRUSBERRY,nil,1,1),
      mon(:ALCREMIE,79,:SWEETVEIL,[:DECORATE,:RECOVER,:GIGADRAIN,:ALLURINGVOICE],:LEFTOVERS,nil,0,1),
      mon(:EXCADRILL,80,:MOLDBREAKER,[:TERABLAST,:IRONHEAD,:ROCKTOMB,:HIGHHORSEPOWER],:ASSAULTVEST,:FAIRY,0,0)
    ].freeze,
    drayton:[
      mon(:DRAGONITE,78,:MULTISCALE,[:EXTREMESPEED,:THUNDERPUNCH,:ICESPINNER,:TAILWIND],:YACHEBERRY,nil,0,1),
      mon(:FLYGON,78,:LEVITATE,[:EARTHQUAKE,:STONEEDGE,:FIREPUNCH,:BREAKINGSWIPE],:LIFEORB,nil,0,0),
      mon(:HAXORUS,79,:MOLDBREAKER,[:EARTHQUAKE,:BREAKINGSWIPE,:IRONHEAD,:DRAGONDANCE],:FOCUSSASH,nil,0,1),
      mon(:SCEPTILE,79,:UNBURDEN,[:DRAGONCHEER,:LEAFSTORM,:XSCISSOR,:ACROBATICS],:WEAKNESSPOLICY,nil,0,0),
      mon(:KINGDRA,79,:SWIFTSWIM,[:RAINDANCE,:ICEBEAM,:HYDROPUMP,:HURRICANE],:EXPERTBELT,nil,0,1),
      mon(:ARCHALUDON,80,:STAMINA,[:ELECTROSHOT,:DRAGONPULSE,:FLASHCANNON,:SNARL],:ASSAULTVEST,:DRAGON,0,0)
    ].freeze,
    kieran:[
      mon(:DRAGONITE,80,:MULTISCALE,[:BREAKINGSWIPE,:HURRICANE,:EXTREMESPEED,:THUNDER],:EXPERTBELT,nil,0,0),
      mon(:POLITOED,80,:DRIZZLE,[:ICEBEAM,:HELPINGHAND,:WEATHERBALL,:PSYCHIC],:WACANBERRY,nil,0,0),
      mon(:PORYGONZ,81,:ADAPTABILITY,[:HYPERBEAM,:SHADOWBALL,:THUNDERBOLT,:ICEBEAM],:LIFEORB,nil,0,2),
      mon(:GRIMMSNARL,81,:PRANKSTER,[:REFLECT,:LIGHTSCREEN,:SPIRITBREAK,:SUCKERPUNCH],:FOCUSSASH,nil,0,0),
      mon(:INCINEROAR,81,:INTIMIDATE,[:DARKESTLARIAT,:FLAREBLITZ,:FAKEOUT,:BRICKBREAK],:SITRUSBERRY,nil,0,0),
      mon(:HYDRAPPLE,82,:SUPERSWEETSYRUP,[:FICKLEBEAM,:TERABLAST,:EARTHPOWER,:GYROBALL],:ASSAULTVEST,:FIGHTING,0,0)
    ].freeze
  }.freeze
  CASH={crispin:12640,amarys:12640,lacey:12800,drayton:12800,kieran:19680}.freeze
  MOVES={crispin: :TEMPERFLARE,amarys: :HARDPRESS,lacey: :ALLURINGVOICE,drayton: :DRAGONCHEER}.freeze
end

module PaldeaBlueberryEliteLeague
  C=PaldeaBlueberryCampus
  A=C::A
  R=PaldeaBlueberryEliteRoster
  FOUR=[:crispin,:amarys,:lacey,:drayton].freeze
  TMS={crispin: :TM207,amarys: :TM225,lacey: :TM227,drayton: :TM226}.freeze
  MAPS={crispin:8082,amarys:8084,lacey:8083,drayton:8085,
        register:8081,kieran:8081,master_ball:8081}.freeze
  LOG="paldea.story.indigo_disk.elite_league.v1".freeze
  NEW={won:[].freeze,claimed:[].freeze,registered:false,champion:false,master_ball:false}.freeze

  def self.state(global)
    stored=A.current_state(global)[LOG]
    s=stored.nil? ? NEW : stored
    # Missing keys in older partial records only get neutral defaults. The
    # existing consistency rules still reject unearned or conflicting receipts.
    s=NEW.merge(s).freeze if s.is_a?(Hash) && (s.keys-NEW.keys).empty?
    valid=s.is_a?(Hash) && s.keys.sort==NEW.keys.sort
    if valid
      w,c=s.values_at(:won,:claimed)
      valid=[w,c].all? { |a| a.is_a?(Array) && a.uniq==a && (a-FOUR).empty? } && (c-w).empty? &&
        [:registered,:champion,:master_ball].all? { |k| [false,true].include?(s[k]) } &&
        (!s[:registered] || (FOUR-w).empty?) && (!s[:champion] || s[:registered]) &&
        (!s[:master_ball] || s[:champion])
    end
    raise ArgumentError,"Invalid Blueberry League receipt" unless valid
    s
  end

  def self.member?(global,bag)
    C.open?(global,bag) && C.state(global)[:step]==:member
  end

  def self.trial?(who,global,bag)
    return false unless member?(global,bag)
    if who==:lacey
      return defined?(PaldeaBlueberryLaceyTrial) && PaldeaBlueberryLaceyTrial.cleared?(global,bag)
    end
    defined?(PaldeaBlueberryEliteTrials) && PaldeaBlueberryEliteTrials.cleared?(who,global,bag)
  end

  def self.at?(scene,ctx)
    rows=defined?(BLUE_PALDEA_BB_LEAGUE) ? BLUE_PALDEA_BB_LEAGUE : {}
    spec=rows[scene]
    map,event,id,hero,here=ctx.values_at(:map,:event,:id,:hero,:still_here)
    return false unless spec && map && hero && here && here.call
    mid,xy,label=spec
    mid==MAPS.fetch(scene) && map.map_id==mid && [hero.x,hero.y]==xy && C::F.owner?(map,event,id,label)
  end

  def self.commit(global,before,change)
    return false unless A.current_state(global)==before
    global.instance_variable_set(A::STORE,before.merge(LOG=>change.freeze).freeze)
    true
  end
  private_class_method :commit

  def self.register(ctx,confirm:)
    global,bag=ctx.values_at(:global,:bag)
    return :wrong_owner unless at?(:register,ctx)
    return :locked unless member?(global,bag)
    old=state(global)
    return :already_registered if old[:registered]
    return :locked unless (FOUR-old[:won]).empty?
    before=A.current_state(global)
    return :declined unless confirm.call==true
    return :stale unless at?(:register,ctx) && member?(global,bag) && commit(global,before,old.merge(registered:true))
    :registered
  end

  def self.champion?(global,bag)
    member?(global,bag) && state(global)[:champion]
  end

  def self.challenge(who,ctx,player:,battle:)
    global,bag=ctx.values_at(:global,:bag)
    return :wrong_owner unless R::TEAMS.key?(who) && at?(who,ctx)
    return :locked unless member?(global,bag)
    old=state(global)
    return :already_won if who==:kieran ? old[:champion] : old[:won].include?(who)
    return :locked unless who==:kieran ? old[:registered] : trial?(who,global,bag)
    return :need_two unless player && player.party.count(&:able?)>=2
    return :busy if @engaged
    before=A.current_state(global)
    money=player.money
    @engaged=true
    begin
      outcome=battle.call(who,R::TEAMS.fetch(who))
      return :unfinished unless [1,2].include?(outcome) && at?(who,ctx) && member?(global,bag) &&
        A.current_state(global)==before
      if outcome==2
        player.heal_party if player.party.none?(&:able?)
        return :lost
      end
      row=who==:kieran ? old.merge(champion:true) : old.merge(won:(old[:won]+[who]).freeze)
      begin
        player.money=money+R::CASH.fetch(who)
        return :won if commit(global,before,row)
      rescue StandardError
        player.money=money
        raise
      end
      player.money=money
      :unfinished
    ensure
      @engaged=false
    end
  end

  # Reward claims are separately idempotent; a full pocket never strands victory.
  def self.reward(who,ctx,item_ok:)
    scene=who==:kieran ? :master_ball : who
    return :wrong_owner unless (FOUR.include?(who) || who==:kieran) && at?(scene,ctx)
    global,bag=ctx.values_at(:global,:bag)
    return :locked unless member?(global,bag)
    old=state(global)
    if who==:kieran
      return :locked unless old[:champion]
      return :already_claimed if old[:master_ball]
      item=:MASTERBALL
      row=old.merge(master_ball:true)
    else
      return :locked unless old[:won].include?(who)
      return :already_claimed if old[:claimed].include?(who)
      item=TMS.fetch(who)
      row=old.merge(claimed:(old[:claimed]+[who]).freeze)
    end
    return :missing_asset unless item_ok.call(item, R::MOVES[who])
    before=A.current_state(global)
    quantity=bag.quantity(item)
    return :pocket_full unless bag.add(item,1)
    if bag.quantity(item)==quantity+1 && at?(scene,ctx) && commit(global,before,row)
      return :received
    end
    bag.remove(item,1) if bag.quantity(item)==quantity+1
    :unfinished
  end

  module TeraAI
    def pbRegisterEnemySpecialAction(index)
      result=super
      target=PaldeaBlueberryEliteLeague.tera
      return result unless target && index.odd?
      actor=@battle.battlers[index]
      if actor && [actor.species,actor.tera_type]==target
        if @battle.pbCanTerastallize?(index) && !@battle.pbRegisteredTerastallize?(index)
          @battle.pbRegisterTerastallize(index)
        end
      elsif @battle.pbRegisteredTerastallize?(index)
        @battle.pbUnregisterTerastallize(index)
      end
      result
    end
  end

  def self.tera; @tera; end

  def self.native_battle(who,team,ctx)
    return nil unless R::TEAMS[who].equal?(team)
    return nil if BattleCreationHelperMethods.skip_battle? || !$game_temp.battle_rules.empty? || @tera
    p=defined?(BLUE_PALDEA_BB_BATTLE_MEDIA) && BLUE_PALDEA_BB_BATTLE_MEDIA[who]
    return nil unless p && p.keys.sort==[:battle,:trainer,:victory] && p.values.all? { |v| v.is_a?(String) && !v.empty? }
    return nil unless defined?(PaldeaAndroidBlueberryLeagueMedia) &&
      PaldeaAndroidBlueberryLeagueMedia.ready?(who,p)
    return nil unless pbResolveBitmap("Graphics/Trainers/#{p[:trainer]}") &&
                      pbResolveBitmap("Graphics/Characters/trainer_#{p[:trainer]}") &&
                      GameData::Item.exists?(:TERAORB) &&
                      Battle::AI.method_defined?(:pbRegisterEnemySpecialAction) &&
                      Battle.method_defined?(:pbCanTerastallize?)
    type=p[:trainer].to_sym
    owner="BluePaldeaIndigoLeague"
    kind=GameData::TrainerType.try_get(type)
    return nil if kind && !kind.flags.include?(owner)
    GameData::TrainerType.register(id:type,real_name:"Liga Blueberry",gender:2,base_money:1,
                                   skill_level:100,flags:[owner]) unless kind
    trainer_party=team.map do |species,level,ability,moves,item,tera,form,gender|
      return nil unless GameData::Species.exists?(species) &&
        GameData::Species.get_species_form(species,form)&.form==form &&
        GameData::Ability.exists?(ability) && GameData::Item.exists?(item) &&
        moves.all? { |id| GameData::Move.exists?(id) } && (!tera || GameData::Type.exists?(tera))
      {species:species,level:level,ability:ability,moves:moves.dup,item:item,form:form,
       gender:gender,tera_type:tera,no_tera:tera.nil?}.reject { |_,v| v.nil? }
    end
    display=who.to_s.capitalize
    trainer=GameData::Trainer.new(id:[type,display,0],trainer_type:type,real_name:display,
                                  version:0,items:[:TERAORB],pokemon:trainer_party).to_trainer
    return nil unless trainer.party.length==team.length
    trainer.party.zip(team).each do |mon,(species,level,ability,moves,item,tera,form,gender)|
      mon.ability=ability
      return nil unless [mon.species,mon.level,mon.ability_id,mon.moves.map(&:id),mon.item_id,mon.form,mon.gender]==
                        [species,level,ability,moves,item,form,gender] && (!tera || mon.tera_type==tera)
    end
    Battle::AI.prepend(TeraAI) unless Battle::AI.ancestors.include?(TeraAI)
    saved=[$PokemonGlobal.nextBattleBGM,$PokemonGlobal.nextBattleVictoryBGM]
    ace=team.last
    begin
      $PokemonGlobal.nextBattleBGM=pbResolveAudioFile(p[:battle])
      $PokemonGlobal.nextBattleVictoryBGM=pbResolveAudioFile("../../Audio/BGM/#{p[:victory]}")
      %w[double canLose cannotRun noPartner noMoney].each { |rule| setBattleRule(rule) }
      setBattleRule("outcomeVar",0)
      @tera=[ace[0],ace[5]].freeze
      MapIDBlueberryFirstRoster.elite(trainer,who,ctx,team) { TrainerBattle.start_core(trainer) }
    ensure
      @tera=nil
      $PokemonGlobal.nextBattleBGM,$PokemonGlobal.nextBattleVictoryBGM=saved
      $game_temp.clear_battle_rules
    end
  end

  def self.event(id,event,scene)
    ctx=C.live(id,event)
    if scene==:register
      return register(ctx,confirm:-> {
        pbConfirmMessage("Recepção: Você venceu os quatro líderes. Registrar o desafio ao campeão?")
      })
    end
    if scene==:master_ball
      who=:kieran
    else
      who=scene
      result=challenge(who,ctx,player:$player,battle:->(key,team) { native_battle(key,team,ctx) })
      return result unless FOUR.include?(who) && [:won,:already_won].include?(result)
    end
    reward(who,ctx,item_ok:->(item,move) {
      d=GameData::Item.try_get(item)
      d && (!move || d.move==move)
    })
  end
end

module PaldeaBlueberryEliteTrials
  L=PaldeaBlueberryEliteLeague
  A=L::A
  C=L::C
  KEY="paldea.story.indigo_disk.elite_trials.v1".freeze
  TRIALS={crispin:8082,amarys:8084,drayton:8085}.freeze
  FEE={crispin:50,amarys:50,drayton:0}.freeze
  EMPTY={paid:[].freeze,cleared:[].freeze,students:[].freeze,food:{}.freeze,traded:[].freeze}.freeze
  RECIPE={onion:1,mustard:1,chili_sauce:1,jalapeno:2,chorizo:1}.freeze
  STUDENTS=[:winter,:craig,:ray].freeze
  ENEMIES={winter:[[:DEWGONG,0,68].freeze,[:SANDSLASH,1,68].freeze].freeze,
           craig:[[:RAMPARDOS,0,68].freeze,[:BASTIODON,0,68].freeze].freeze,
           ray:[[:ZEBSTRIKA,0,68].freeze,[:MAGNEZONE,0,68].freeze].freeze}.freeze
  TRADES={
    potato_battle:[{}, {potato_salad:1},true],
    mayo_battle:[{}, {mayo:1},true],
    question:[{mayo:1},{egg:1,vinegar:1,oil:1},false],
    potato_trade:[{potato_salad:1},{prosciutto:1,onion:1,cucumber:1},false],
    chili:[{}, {chili_sauce:1},false],
    egg_trade:[{egg:1},{chorizo:1},false],
    spicy_trade:[{prosciutto:1,oil:1},{jalapeno:1},false],
    vinegar_trade:[{vinegar:1},{mustard:1},false],
    extra_chili:[{}, {jalapeno:1},true]
  }.transform_values { |take,give,fight| [take.freeze,give.freeze,fight].freeze }.freeze
  INGREDIENTS=TRADES.values.flat_map { |take,give,_| take.keys+give.keys }.uniq.freeze

  def self.state(g)
    s=(A.current_state(g)[KEY].nil? ? EMPTY : A.current_state(g)[KEY])
    raise ArgumentError,"Invalid BB League trial receipt" unless s.is_a?(Hash) && s.keys.sort==EMPTY.keys.sort &&
      [:paid,:cleared].all? { |x| s[x].is_a?(Array) && s[x].uniq==s[x] && (s[x]-TRIALS.keys).empty? } &&
      (s[:cleared]-s[:paid]).empty? &&
      s[:students].is_a?(Array) && s[:students].uniq==s[:students] && (s[:students]-STUDENTS).empty? &&
      s[:food].is_a?(Hash) && (s[:food].keys-INGREDIENTS).empty? &&
      s[:food].values.all? { |n| n.is_a?(Integer) && n.positive? } &&
      s[:traded].is_a?(Array) && s[:traded].uniq==s[:traded] && (s[:traded]-TRADES.keys).empty?
    s
  end

  def self.at?(map_id,key,ctx)
    rows=defined?(BLUE_PALDEA_BB_TRIALS) ? BLUE_PALDEA_BB_TRIALS : {}
    row=rows[key]
    map,event,id,hero,here=ctx.values_at(:map,:event,:id,:hero,:still_here)
    return false unless row && map && hero && here && here.call
    m,xy,label=row
    m==map_id && map.map_id==m && [hero.x,hero.y]==xy && C::F.owner?(map,event,id,label)
  end

  def self.cleared?(kind,g,bag)
    L.member?(g,bag) && state(g)[:cleared].include?(kind)
  end

  def self.open?(kind,g,bag)
    L.member?(g,bag) && state(g)[:paid].include?(kind) && !state(g)[:cleared].include?(kind)
  end

  def self.save(g,before,row,extra={})
    return false unless A.current_state(g)==before
    g.instance_variable_set(A::STORE,before.merge(extra).merge(KEY=>row.freeze).freeze)
    true
  end
  private_class_method :save

  def self.enrol(kind,ctx,confirm:)
    return :wrong_owner unless TRIALS.key?(kind) && at?(TRIALS.fetch(kind),[kind,:reception],ctx)
    g,bag=ctx.values_at(:global,:bag)
    return :locked unless L.member?(g,bag)
    old=state(g)
    return :already_paid if old[:paid].include?(kind)
    before=A.current_state(g)
    purse=C.state(g)
    fee=FEE.fetch(kind)
    return :not_enough_bp if purse[:bp]<fee
    return :declined unless confirm.call(fee)==true
    return :stale unless at?(TRIALS.fetch(kind),[kind,:reception],ctx) && L.member?(g,bag)
    return :stale unless save(g,before,old.merge(paid:(old[:paid]+[kind]).freeze),
                              C::STATE=>purse.merge(bp:purse[:bp]-fee).freeze)
    :enrolled
  end

  def self.trade(kind,ctx,option: :exchange,perform:)
    return :wrong_owner unless TRADES.key?(kind) && at?(8082,[:crispin,kind],ctx)
    g,bag=ctx.values_at(:global,:bag)
    return :locked unless open?(:crispin,g,bag)
    old=state(g)
    return :already if old[:traded].include?(kind)
    return :wrong_option unless option==:exchange || (kind==:extra_chili && option==:pay)
    input,output,battle=TRADES.fetch(kind)
    return :insufficient unless input.all? { |i,n| old[:food].fetch(i,0)>=n }
    before=A.current_state(g)
    purse=C.state(g)
    return :not_enough_bp if option==:pay && purse[:bp]<50
    return :busy if @busy
    @busy=true
    begin
      result=perform.call(kind,option)
      return :unfinished unless result==(battle && option!=:pay ? 1 : true)
      return :stale unless at?(8082,[:crispin,kind],ctx) && open?(:crispin,g,bag)
      food=old[:food].dup
      input.each { |i,n| food[i]-=n; food.delete(i) if food[i].zero? }
      output.each { |i,n| food[i]=food.fetch(i,0)+n }
      extra=option==:pay ? {C::STATE=>purse.merge(bp:purse[:bp]-50).freeze} : {}
      return :stale unless save(g,before,old.merge(food:food.freeze,traded:(old[:traded]+[kind]).freeze),extra)
      :exchanged
    ensure
      @busy=false
    end
  end

  def self.sandwich(ctx,assemble:)
    return :wrong_owner unless at?(8082,[:crispin,:sandwich],ctx)
    g,bag=ctx.values_at(:global,:bag)
    return :locked unless open?(:crispin,g,bag)
    old=state(g)
    before=A.current_state(g)
    selection=assemble.call(old[:food])
    return :cancelled if selection.nil?
    return :not_spicy unless selection==RECIPE && selection.all? { |i,n| old[:food].fetch(i,0)>=n }
    return :stale unless at?(8082,[:crispin,:sandwich],ctx) && open?(:crispin,g,bag)
    return :stale unless save(g,before,old.merge(food:{}.freeze,cleared:(old[:cleared]+[:crispin]).freeze))
    :cleared
  end

  # Sessions are intentionally volatile, not persisted mid-flight.
  # Every hoop and finish position must be witnessed by the signed-course adapter.
  def self.begin_flight(ctx,clock:,mounted:,course:)
    return :wrong_owner unless at?(8084,[:amarys,:flight_start],ctx)
    g,bag=ctx.values_at(:global,:bag)
    return :locked unless open?(:amarys,g,bag)
    return :unavailable unless mounted.call && course.is_a?(Hash) && course[:hoops].is_a?(Array) &&
      course[:hoops].size>1 && course[:hoops].uniq==course[:hoops] &&
      course[:seconds].is_a?(Integer) && course[:seconds].positive? && !course[:hoops].include?(course[:finish])
    @flight={global:g,bag:bag,clock:clock,expires:clock.call+course[:seconds],
             hoops:course[:hoops].dup.freeze,finish:course[:finish],next:0}.freeze
    :started
  end

  def self.fly_through(ctx,checkpoint,mounted:,observed:)
    s=@flight
    return :locked unless s && ctx[:global].equal?(s[:global]) && ctx[:bag].equal?(s[:bag])
    if s[:clock].call>s[:expires] || !mounted.call || !open?(:amarys,s[:global],s[:bag])
      @flight=nil
      return :reset
    end
    return :wrong_owner unless at?(8084,[:amarys,checkpoint],ctx) && observed.call(checkpoint)==true
    if checkpoint==s[:finish] && s[:next]==s[:hoops].size
      before=A.current_state(s[:global])
      old=state(s[:global])
      @flight=nil
      return :stale unless save(s[:global],before,old.merge(cleared:(old[:cleared]+[:amarys]).freeze))
      return :cleared
    end
    return :out_of_order unless checkpoint==s[:hoops][s[:next]]
    @flight=s.merge(next:s[:next]+1).freeze
    :next
  end

  def self.school_duel(who,ctx,player:,caught_here:,battle:)
    return :wrong_owner unless STUDENTS.include?(who) && at?(8085,[:drayton,who],ctx)
    g,bag=ctx.values_at(:global,:bag)
    return :locked unless open?(:drayton,g,bag)
    old=state(g)
    return :already if old[:students].include?(who)
    party=player && player.party
    return :need_terarium_team unless party && party.count(&:able?)>=2 &&
      party.all? { |p| caught_here.call(p)==true }
    before=A.current_state(g)
    return :busy if @busy
    @busy=true
    begin
      outcome=battle.call(who,ENEMIES.fetch(who))
      return :stale unless at?(8085,[:drayton,who],ctx) && open?(:drayton,g,bag) && A.current_state(g)==before
      return :lost if outcome==2
      return :unfinished unless outcome==1
      receipts=(old[:students]+[who]).freeze
      complete=(STUDENTS-receipts).empty?
      clear=complete ? (old[:cleared]+[:drayton]).freeze : old[:cleared]
      return :stale unless save(g,before,old.merge(students:receipts,cleared:clear))
      complete ? :cleared : :won
    ensure
      @busy=false
    end
  end
end

module PaldeaBlueberryPhysicalLaceyDuel
  C=PaldeaBlueberryCampus
  Q=PaldeaBlueberryLaceyTrial
  E=PaldeaBlueberryEliteLeague

  def self.dispatch(ctx,player:,quiz:,duel:,media_ready:)
    return :wrong_owner unless Q.valid_scene?(:lacey,ctx)
    global,bag=ctx.values_at(:global,:bag)
    return quiz.call unless Q.cleared?(global,bag)
    # The League adapter can finish a pending TM claim after a prior win even
    # if the current party is not battle-ready or tracks were later moved.
    return duel.call if E.state(global)[:won].include?(:lacey)
    return :need_two unless player && player.party.count(&:able?)>=2
    return :media_sealed unless media_ready.call==true
    duel.call
  end

  def self.media_armed?
    media=defined?(BLUE_PALDEA_BB_BATTLE_MEDIA) && BLUE_PALDEA_BB_BATTLE_MEDIA[:lacey]
    !!(media && media[:trainer]=="PALDEA_QA_BB_LACEY_ELITE" &&
      defined?(PaldeaAndroidBlueberryLeagueMedia) && PaldeaAndroidBlueberryLeagueMedia.ready?(:lacey,media))
  end

  def self.event(id,event)
    ctx=C.live(id,event)
    result=dispatch(ctx,player:$player,quiz:-> {PaldeaBlueberryCoastalCourt.lacey(id,event)},
        duel:-> {E.event(id,event,:lacey)},media_ready:method(:media_armed?))
    pbMessage("Lacey: Você precisa de dois Pokémon prontos para esta batalha em duplas.") if result==:need_two
    pbMessage("O desafio está concluído. A batalha ainda aguarda os recursos originais.") if result==:media_sealed
    result
  end
end
