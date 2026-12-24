# Android offline candidate, kept disconnected from production boot.
# Cascarrafa/Porto Marinada story state and the in-game Wakame gym test.
# This module owns no general shop, wallet, real-money or game-wide currency hooks.
module PaldeaKofuTest
  H=PaldeaTreasureHunt
  A=H::A
  F=H::F
  KEY="paldea.cascarrafa.kofu.quest.v1".freeze
  BUDGET=50_000
  OPENING=10_000
  OPPONENTS={old: [5_000,25_000].freeze,young: [10_000,40_000].freeze}.freeze
  MAPS={desk: [8006,"Paldea: Kofu's forgotten wallet [QA]"].freeze,
        guard: [8007,"Paldea: Kofu's market apprentice [QA]"].freeze,
        kofu: [8007,"Paldea: give Kofu his wallet [QA]"].freeze,
        auction: [8007,"Paldea: Hoenn wakame auction [QA]"].freeze}.freeze
  STAGES=[:carrying_wallet,:guard_defeated,:auction_ready,:auction_won].freeze

  def self.state(global)
    x=A.current_state(global)[KEY]
    valid=x.nil? || x.is_a?(Hash) && x.keys.sort==[:paid,:stage] && STAGES.include?(x[:stage]) &&
      (x[:stage]==:auction_won ? (OPENING..BUDGET).cover?(x[:paid]) : x[:paid].nil?)
    raise ArgumentError,"Unrecognized Kofu test state" unless valid
    x
  end

  def self.ready_for_gym?(global)
    H.briefed?(global) && state(global)&.fetch(:stage)==:auction_won
  end

  def self.write(global,prior,stage,paid=nil)
    return false unless A.current_state(global)==prior
    global.instance_variable_set(A::STORE,prior.merge(KEY=>{stage:stage,paid:paid}.freeze).freeze)
    true
  end

  # In-game bid choices only; the isolated escrow is never added to the bag
  # or player's balance before a winning settlement.
  def self.open_auction
    {price:0,leader:nil,rivals:[:old,:young].freeze,trace:[].freeze}.freeze
  end

  def self.choices(game)
    return [OPENING,OPENING+5_000] if game.fetch(:price)==0
    [game.fetch(:price)+5_000,game.fetch(:price)+10_000].select { |n| n<=BUDGET }
  end

  def self.offer(game,value)
    raise ArgumentError,"Unexpected market state" if game[:leader]==:player || game[:rivals].empty?
    raise ArgumentError,"Invalid bid for available escrow" unless choices(game).include?(value)
    price=value
    leader=:player
    trace=game[:trace]+[[:player,value].freeze]
    left=game[:rivals].dup
    left.dup.each do |rival|
      raise ArgumentError,"Unregistered rival" unless OPPONENTS.key?(rival)
      increment,cap=OPPONENTS.fetch(rival)
      bid=price+increment
      if bid<=cap
        price=bid
        leader=rival
        trace<<[rival,bid].freeze
      else
        left.delete(rival)
      end
    end
    {price:price,leader:leader,rivals:left.freeze,trace:trace.freeze}.freeze
  end

  def self.simulate(selections)
    game=open_auction
    selections.each do |index|
      return nil unless [0,1].include?(index) && !game[:rivals].empty?
      bid=choices(game)[index]
      return nil unless bid
      game=offer(game,bid)
    end
    game[:leader]==:player && game[:rivals].empty? ? game[:price] : nil
  end

  def self.do_step(global:,map:,event:,id:,step:,battle:,choose:,reset:)
    spec=MAPS[step]
    return :wrong_owner unless spec && map && map.map_id==spec[0] && F.owner?(map,event,id,spec[1])
    return :briefing_required unless H.briefed?(global)
    current=state(global)&.fetch(:stage)
    expectation={desk:nil,guard: :carrying_wallet,kofu: :guard_defeated,auction: :auction_ready}
    return :already_done if current==:auction_won || step==:desk && current
    return :earlier_phase_required unless current==expectation.fetch(step)
    return :busy if @busy
    @busy=true
    begin
      before=A.current_state(global)
      paid=nil
      target=case step
      when :desk then :carrying_wallet
      when :guard
        answer=battle.call
        if answer==2 && A.current_state(global)==before
          reset.call
          return :lost_retry
        end
        return :unfinished unless answer==1
        :guard_defeated
      when :kofu then :auction_ready
      when :auction
        game=open_auction
        4.times do
          legal=choices(game)
          move=choose.call(game,legal)
          return :auction_deferred unless move.is_a?(Integer) && move>=0 && move<legal.length
          game=offer(game,legal[move])
          break if game[:leader]==:player && game[:rivals].empty?
        end
        return :unfinished unless game[:leader]==:player && game[:rivals].empty?
        paid=game[:price]
        :auction_won
      end
      write(global,before,target,paid) ? target : :unfinished
    ensure
      @busy=false
    end
  end
end

# Map-local adaptation of Kofu's wallet errand, Hugo's battle and the story auction.
module PaldeaKofuMarket
  Q=PaldeaKofuTest
  WALLET=:PALDEA_KOFU_WALLET
  TYPE=:PALDEA_QA_HUGO
  STANCES={desk:[33,42],guard:[29,40],kofu:[31,40],auction:[33,40]}.freeze
  PARTY=[
    [:FLOATZEL,28,[:WATERGUN,:BITE,:SWIFT,:AQUAJET].freeze].freeze,
    [:CLAUNCHER,28,[:FLAIL,:AQUAJET,:SMACKDOWN,:HONECLAWS].freeze].freeze
  ].freeze

  def self.item
    slot=GameData::Item.get(:BICYCLE).pocket
    existing=GameData::Item.try_get(WALLET)
    if existing
      return existing.is_key_item? && existing.pocket==slot && existing.has_flag?("PaldeaKofuWallet")
    end
    GameData::Item.register({id:WALLET,real_name:"Carteira de Kofu",real_name_plural:"Carteiras de Kofu",
      real_description:"Kofu esqueceu esta carteira antes de partir para Porto Marinada.",
      pocket:slot,price:0,sell_price:0,consumable:false,flags:["KeyItem","PaldeaKofuWallet"]})
    true
  end

  def self.hugo
    return nil if BattleCreationHelperMethods.skip_battle? || !$game_temp.battle_rules.empty?
    type=GameData::TrainerType.try_get(TYPE)
    if type
      return nil unless type.flags.include?("PaldeaKofuHugoQA")
    else
      return nil unless pbResolveBitmap("Graphics/Trainers/#{TYPE}") && pbResolveBitmap("Graphics/Characters/trainer_#{TYPE}")
      GameData::TrainerType.register({id:TYPE,real_name:"Treinador de Ginásio",gender:0,
                                     base_money:140,skill_level:70,flags:["PaldeaKofuHugoQA"]})
    end
    party=PARTY.map do |species,level,moves|
      return nil unless GameData::Species.exists?(species) && moves.all? { |move| GameData::Move.exists?(move) }
      {species:species,level:level,moves:moves.dup,gender:0,no_tera:true}
    end
    trainer=GameData::Trainer.new({id:[TYPE,"Hugo",0],trainer_type:TYPE,real_name:"Hugo",
                                  version:0,items:[],pokemon:party}).to_trainer
    before=$player.money
    begin
      %w[single canLose cannotRun noPartner noMoney].each { |rule| setBattleRule(rule) }
      setBattleRule("outcomeVar",0)
      answer=MapIDKofuScore.playing(8007) { PaldeaKofuExactDuel.run(8007,trainer) { TrainerBattle.start_core(trainer) } }
      $player.money=before+3920 if answer==1
      answer
    ensure
      $game_temp.clear_battle_rules
    end
  end

  def self.choose(game,options)
    return nil if options.empty?
    info=game[:price]==0 ? "A primeira oferta pela wakame é de 10.000." : "Maior oferta atual: #{game[:price]}."
    pbMessage(info,options.map { |n| "Oferecer #{n}" }+["Sair do leilão"],options.length+1)
  end

  def self.run(id,event,phase)
    spec=Q::MAPS[phase]
    return unless spec && Q::H.briefed?($PokemonGlobal) && $game_map&.map_id==spec[0] &&
                Q::F.owner?($game_map,event,id,spec[1]) && [$game_player.x,$game_player.y]==STANCES[phase] && item
    initial=Q.state($PokemonGlobal)&.fetch(:stage)
    bag_before=Marshal.load(Marshal.dump($bag.pockets))
    state_before=Q::A.current_state($PokemonGlobal)
    coins=$player.money
    case phase
    when :desk
      if initial.nil?
        unless $bag.quantity(WALLET)==0 && $bag.can_add?(WALLET,1) && $bag.add_all(WALLET,1) &&
               $bag.quantity(WALLET)==1
          $bag.pockets.replace(bag_before)
          pbMessage("Recepção: Abra espaço na Bolsa para a carteira do Kofu.")
          return
        end
      end
    when :guard
      return if initial==:carrying_wallet && $bag.quantity(WALLET)!=1
    when :kofu
      if initial==:guard_defeated
        unless $bag.quantity(WALLET)==1 && $bag.remove(WALLET,1) && $bag.quantity(WALLET)==0
          $bag.pockets.replace(bag_before)
          return
        end
      end
    end
    result=Q.do_step(global:$PokemonGlobal,map:$game_map,event:event,id:id,step:phase,battle:method(:hugo),
                     choose:method(:choose),reset:-> { $player.heal_party })
    if phase==:desk && initial.nil? && result!=:carrying_wallet ||
       phase==:kofu && initial==:guard_defeated && result!=:auction_ready
      $bag.pockets.replace(bag_before)
    end
    $player.money=coins if phase==:guard && initial==:carrying_wallet && result!=:guard_defeated && $player.money!=coins
    case result
    when :carrying_wallet
      pbMessage("Recepção: Kofu saiu correndo para Porto Marinada e deixou a carteira cair. Leve-a ao mercado, por favor.")
    when :guard_defeated
      pbMessage("Hugo: Você venceu. Pode entregar a carteira ao Kofu.")
    when :lost_retry
      pbMessage("Hugo: Recupere sua equipe e volte quando quiser tentar de novo.")
    when :auction_ready
      pbMessage("Kofu: Obrigado pela carteira! Use 50.000 do meu dinheiro para comprar wakame de Hoenn no leilão.")
    when :auction_won
      paid=Q.state($PokemonGlobal).fetch(:paid)
      begin
        $player.money=coins+Q::BUDGET-paid
      rescue StandardError
        $player.money=coins
        $PokemonGlobal.instance_variable_set(Q::A::STORE,state_before)
        raise
      end
      pbMessage("Kofu: Arrematou a wakame por #{paid}! Pode ficar com o troco. Nos vemos no ginásio.")
    when :already_done
      pbMessage("A prova de Porto Marinada já está concluída.") if initial==:auction_won
    end
    result
  end
end

# Gate only these approved province edge actions; do not affect the rest of Paldea.
module PaldeaKofuTransit
  H=PaldeaTreasureHunt
  EDGES={
    city_to_asado:[8006,[1,39],"Paldea: Cascarrafa road to Asado [QA]"],
    asado_to_city:[8034,[80,31],"Paldea: Asado road to Cascarrafa [QA]"],
    asado_to_port:[8034,[1,22],"Paldea: Asado road to Porto Marinada [QA]"],
    port_to_asado:[8007,[52,16],"Paldea: Porto Marinada road to Asado [QA]"],
  }.freeze

  def self.guard?(id,event,edge)
    spec=EDGES[edge]
    spec && $game_map&.map_id==spec[0] && H::F.owner?($game_map,event,id,spec[2]) &&
      [$game_player.x,$game_player.y]==spec[1] && H.briefed?($PokemonGlobal)
  end
end

# Cascarrafa's native battle and rewards. Only the completed Kofu auction permits access.
module PaldeaCascarrafaKofu
  Q=PaldeaKofuTest
  A=Q::A
  F=Q::F
  MAP=8006
  STAND=[40,39].freeze
  ACTOR=[40,38].freeze
  NAME="Paldea: Kofu at the Cascarrafa battle court [QA]".freeze
  WON="paldea.cascarrafa.kofu.won.v1".freeze
  TM="paldea.cascarrafa.kofu.chilling_water.v1".freeze
  TRAINER=:PALDEA_QA_KOFU
  ITEM=:PALDEA_TM022_CHILLING_WATER
  WIN=5400
  TEAM=[
    [:VELUZA,29,:MOLDBREAKER,[:SLASH,:PLUCK,:AQUACUTTER].freeze,0,nil].freeze,
    [:WUGTRIO,29,:GOOEY,[:MUDSLAP,:WATERPULSE,:HEADBUTT].freeze,0,nil].freeze,
    [:CRABOMINABLE,30,:IRONFIST,[:CRABHAMMER,:ROCKSMASH,:SLAM].freeze,0,:WATER].freeze,
  ].freeze

  def self.badge?(global)
    Q.ready_for_gym?(global) && A.current_state(global)[WON]==true
  end

  def self.reward(global,bag,compatible)
    return :no_badge unless badge?(global)
    rows=A.current_state(global)
    return :already_claimed if rows[TM]
    return :tm_unavailable unless compatible.call
    return :tm_pending unless bag.can_add?(ITEM,1)
    prior=bag.quantity(ITEM)
    pockets=bag.pockets
    snapshot=Marshal.load(Marshal.dump(pockets))
    begin
      unless bag.add_all(ITEM,1) && bag.quantity(ITEM)==prior+1
        pockets.replace(snapshot)
        return :tm_pending
      end
      global.instance_variable_set(A::STORE,rows.merge(TM=>true).freeze)
    rescue StandardError
      pockets.replace(snapshot)
      return :tm_pending
    end
    :tm_granted
  end

  def self.challenge(global:,map:,event:,id:,player:,hero:,bag:,battle:,heal:,compatible:)
    return :wrong_owner unless map && map.map_id==MAP && F.owner?(map,event,id,NAME) &&
                               [hero.x,hero.y,hero.direction]==[*STAND,8] && [event.x,event.y]==ACTOR
    return :trial_required unless Q.ready_for_gym?(global)
    return :busy if @engaged
    @engaged=true
    begin
      unless badge?(global)
        before=A.current_state(global)
        result=battle.call(TEAM)
        return :unfinished unless A.current_state(global)==before
        if result==2
          heal.call(player)
          return :lost_retry
        end
        return :unfinished unless result==1
        cash=player.money
        begin
          player.money=cash+WIN
          global.instance_variable_set(A::STORE,before.merge(WON=>true).freeze)
        rescue StandardError
          player.money=cash
          return :payout_failed
        end
      end
      reward(global,bag,compatible)
    ensure
      @engaged=false
    end
  end

  def self.native_active?
    @native_active==true
  end

  module FinalTeraOnly
    def pbRegisterEnemySpecialAction(index)
      result=super
      return result unless PaldeaCascarrafaKofu.native_active? && index.odd?
      actor=@battle.battlers[index]
      if actor && actor.species==:CRABOMINABLE && actor.tera_type==:WATER
        if @battle.pbCanTerastallize?(index) && !@battle.pbRegisteredTerastallize?(index)
          @battle.pbRegisterTerastallize(index)
        end
      elsif @battle.pbRegisteredTerastallize?(index)
        @battle.pbUnregisterTerastallize(index)
      end
      result
    end
  end

  module RegionalWugtrio
    def types
      return [:WATER] if PaldeaCascarrafaKofu.original_wugtrio?(self)
      super
    end
  end

  def self.original_wugtrio?(foe)
    foe.species==:WUGTRIO && foe.equal?(@water_foe)
  end

  def self.with_water_foe(foe)
    old=@water_foe
    @water_foe=foe
    yield
  ensure
    @water_foe=old
  end

  def self.native(team)
    return nil if BattleCreationHelperMethods.skip_battle? || !$game_temp.battle_rules.empty?
    return nil unless GameData::TrainerType.exists?(TRAINER) && GameData::Item.exists?(:TERAORB) &&
       Battle::AI.method_defined?(:pbRegisterEnemySpecialAction) && Battle.method_defined?(:pbCanTerastallize?)
    party=team.map do |species,level,ability,moves,gender,tera|
      return nil unless GameData::Species.exists?(species) && GameData::Ability.exists?(ability) &&
                        moves.all? { |m| GameData::Move.exists?(m) }
      {species:species,level:level,ability:ability,ability_index:0,moves:moves.dup,gender:gender,
       no_tera:tera.nil?,tera_type:tera}
    end
    spec=GameData::Trainer.new({id:[TRAINER,"Kofu",0],trainer_type:TRAINER,real_name:"Kofu",version:0,
                               items:[:TERAORB],pokemon:party})
    trainer=spec.to_trainer
    return nil unless trainer.party.length==team.length
    team.zip(trainer.party).each do |entry,foe|
      species,level,ability,=entry
      return nil unless foe.species==species && foe.level==level
      foe.ability=ability
      return nil unless foe.ability_id==ability

    end
    Pokemon.prepend(RegionalWugtrio) unless Pokemon.ancestors.include?(RegionalWugtrio)
    water_foe=trainer.party.find { |p| p.species==:WUGTRIO }
    Battle::AI.prepend(FinalTeraOnly) unless Battle::AI.ancestors.include?(FinalTeraOnly)
    %w[single canLose cannotRun noPartner noMoney].each { |rule| setBattleRule(rule) }
    setBattleRule("outcomeVar",0)
    begin
      @native_active=true
      with_water_foe(water_foe) { MapIDKofuScore.playing(8006) { PaldeaKofuExactDuel.run(8006,trainer) { TrainerBattle.start_core(trainer) } } }
    ensure
      @native_active=false
      $game_temp.clear_battle_rules
    end
  end

  ITEM_FLAG="PaldeaCascarrafaChillingWater".freeze
  def self.prepare_tm
    # Regional aliases avoid the donor's differently named/numbered TMs.
    candidate=GameData::Item.try_get(ITEM)
    return candidate.is_TM? && candidate.move==:CHILLINGWATER &&
           candidate.has_flag?(ITEM_FLAG) if candidate
    return false unless GameData::Move.exists?(:CHILLINGWATER)
    donor=GameData::Item.try_get(:TM021)
    return false unless donor && donor.is_machine?
    GameData::Item.register({id:ITEM,real_name:"MT022",real_name_plural:"MT022",
      real_description:"Ensina o golpe Chilling Water.",move: :CHILLINGWATER,
      pocket:donor.pocket,field_use:3,price:0,sell_price:0,
      consumable:false,flags:[ITEM_FLAG]})
    obj=GameData::Item.try_get(ITEM)
    obj && obj.is_TM? && obj.move==:CHILLINGWATER && obj.has_flag?(ITEM_FLAG)
  end

  EXTERIOR_CLERK=Q::MAPS.fetch(:desk).last
  LOBBY_EXIT="Paldea: Exit Cascarrafa reception [QA]".freeze
  COURT_CLERK="Paldea: Reception escort to Kofu's court [QA]".freeze
  COURT_EXIT="Paldea: Exit Kofu's court [QA]".freeze

  def self.event?(id,event,label,x,y,face)
    Q::H.briefed?($PokemonGlobal) && $game_map&.map_id==MAP &&
      F.owner?($game_map,event,id,label) &&
      [$game_player.x,$game_player.y,$game_player.direction]==[x,y,face]
  end

  def self.lobby?(id,event)
    event?(id,event,EXTERIOR_CLERK,33,42,6) && Q.ready_for_gym?($PokemonGlobal)
  end

  def self.leave_lobby?(id,event)
    event?(id,event,LOBBY_EXIT,86,20,2)
  end

  def self.court?(id,event)
    event?(id,event,COURT_CLERK,87,10,8) && Q.ready_for_gym?($PokemonGlobal)
  end

  def self.leave_court?(id,event)
    event?(id,event,COURT_EXIT,37,40,2)
  end

  def self.register
    flag="PaldeaCascarrafaKofuQA"
    existing=GameData::TrainerType.try_get(TRAINER)
    return existing.flags.include?(flag) if existing
    return false unless pbResolveBitmap("Graphics/Trainers/#{TRAINER}") &&
                        pbResolveBitmap("Graphics/Characters/PaldeaQAKofuHost")
    GameData::TrainerType.register({id:TRAINER,real_name:"Líder de Ginásio",gender:0,
      base_money:180,skill_level:100,flags:[flag]})
    true
  end

  def self.match(id,event)
    return unless event?(id,event,NAME,*STAND,8) && Q.ready_for_gym?($PokemonGlobal) && register
    already=badge?($PokemonGlobal)
    result=challenge(global:$PokemonGlobal,map:$game_map,event:event,id:id,player:$player,
      hero:$game_player,bag:$bag,battle:method(:native),heal:->(p) { p.heal_party },
      compatible:method(:prepare_tm))
    pbMessage("Kofu: A Insígnia da Água é sua!") if !already && badge?($PokemonGlobal)
    case result
    when :tm_granted then pbMessage("Kofu: Leve também a MT022, Chilling Water!")
    when :tm_pending then pbMessage("Kofu: Volte quando tiver espaço na Bolsa para a MT022.")
    when :tm_unavailable then pbMessage("Kofu: Sua insígnia está registrada. A MT022 ainda não está disponível.")
    when :lost_retry then pbMessage("Kofu: Recupere sua equipe e volte a me desafiar.")
    end
    result
  end
end

# Item database is in-memory; restore the regional record after a cold Continue
# before opening the bag, including saves that left Paldea after claiming it.
if defined?(EventHandlers)
  EventHandlers.add(:on_enter_map,:paldea_restore_kofu_tm,proc { |_prior|
    gym=PaldeaCascarrafaKofu
    world=$PokemonGlobal
    gym.prepare_tm if world && gym::A.current_state(world)[gym::TM]==true
  })
end

# Windows. The in-memory item records have to exist before opening a restored bag.
# The Android extension's owner must call this only after database loading.
# Reject before enabling the episode's entrances; do not raise in main boot.
module PaldeaKofuAdmission
  def self.preflight?
    return false unless defined?(GameData::Item) && defined?(GameData::Move)
    donor = GameData::Item.try_get(:TM021)
    cycle = GameData::Item.try_get(:BICYCLE)
    return false unless donor && donor.is_machine? && cycle &&
                        GameData::Move.exists?(:CHILLINGWATER)
    wallet = GameData::Item.try_get(PaldeaKofuMarket::WALLET)
    tm = GameData::Item.try_get(PaldeaCascarrafaKofu::ITEM)
    return false if wallet && !(wallet.is_key_item? && wallet.pocket == cycle.pocket &&
                                wallet.has_flag?("PaldeaKofuWallet"))
    return false if tm && !(tm.is_TM? && tm.move == :CHILLINGWATER &&
                             tm.has_flag?(PaldeaCascarrafaKofu::ITEM_FLAG))
    true
  end
end

# Scope battle music to these two owned calls. Explicit events and user settings win.
module MapIDKofuScore
  TRACKS = {
    8006=>["Pokemon SV Gym Leader Battle.ogg","Pokemon SV Gym Leader Victory.ogg"],
    8007=>["Blue_Paldea_SV_039.ogg","Blue_Paldea_SV_040.ogg"]
  }.freeze
  def self.playing(mid)
    old=Thread.current[:mapid_kofu_duel]
    Thread.current[:mapid_kofu_duel]=mid
    yield
  ensure
    Thread.current[:mapid_kofu_duel]=old
  end
  def self.cue(victory)
    mid=Thread.current[:mapid_kofu_duel]
    return unless mid && $game_map&.map_id==mid && TRACKS.key?(mid)
    explicit=victory ? $PokemonGlobal&.nextBattleVictoryBGM : $PokemonGlobal&.nextBattleBGM
    return explicit.clone if explicit
    group=victory ? "trainerVictory" : (mid==8006 ? "gym" : "trainer")
    pref=BlueMusic.entry("global",group)
    return if pref && !BlueMusic.kanto_factory_pool?(group,pref)
    name=TRACKS.fetch(mid)[victory ? 1 : 0]
    return unless BlueMusic.valid_track?(name)
    RPG::AudioFile.new(victory ? "../../Audio/BGM/"+name : name,85,100)
  end
  module Hooks
    private
    def pbGetTrainerBattleBGM(*args,**kw)
      MapIDKofuScore.cue(false) || super
    end
    def pbGetTrainerBattleBGMFromType(*args,**kw)
      MapIDKofuScore.cue(false) || super
    end
    def pbGetTrainerVictoryBGM(*args,**kw)
      MapIDKofuScore.cue(true) || super
    end
  end
end
Object.prepend(MapIDKofuScore::Hooks)

# Restore only the in-memory definition for a genuinely carried wallet.
# Never inspect PokemonBag#pockets here: it can normalize against the item DB.
module PaldeaKofuWalletResume
  def self.call(world, bag)
    return false unless world && bag && PaldeaTreasureHunt.briefed?(world)
    state = PaldeaKofuTest.state(world)
    return false unless state && [:carrying_wallet,:guard_defeated].include?(state[:stage])
    raw = bag.instance_variable_get(:@pockets)
    return false unless raw.is_a?(Array)
    matches = raw.select { |p| p.is_a?(Array) }.flat_map { |p|
      p.select { |r| r.is_a?(Array) && r[0] == PaldeaKofuMarket::WALLET }
    }
    return false unless matches == [[PaldeaKofuMarket::WALLET,1]]
    !!PaldeaKofuMarket.item
  rescue ArgumentError
    false
  end
end
if defined?(EventHandlers)
  EventHandlers.add(:on_enter_map,:paldea_restore_kofu_wallet,proc { |_prior|
    PaldeaKofuWalletResume.call($PokemonGlobal,$bag)
  })
end
