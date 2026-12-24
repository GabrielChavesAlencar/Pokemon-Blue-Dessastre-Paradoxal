module PaldeaAndroidGymKit
  def battle(type,name,team,types:{},forms:{},format: :single,style:nil)
    unless PaldeaAndroidGymDuel.owner?(type)
      return nil unless forms.empty? && format==:single && style.nil?
      return super(type,name,team,types:types)
    end
    return nil if @in_match || BattleCreationHelperMethods.skip_battle? || !$game_temp.battle_rules.empty?
    return nil unless GameData::TrainerType.exists?(type) && [:single,:double].include?(format)
    held_slots=team.each_index.select { |i| team[i][6] }
    unless held_slots.empty?
      ace = { PALDEA_QA_ZERO_SADA: :ROARINGMOON, PALDEA_QA_ZERO_TURO: :IRONVALIANT }[type]
      media=defined?(PaldeaRecursosFinais) && Thread.current[PaldeaRecursosFinais::CONTEXT]
      return nil unless ace && media && media[:phase]==:professor && PaldeaRecursosFinais.owner?(type) &&
        format==:single && team.length==6 && held_slots==[5] && team[5][0]==ace &&
        team[5][6]==:BOOSTERENERGY && GameData::Item.exists?(:BOOSTERENERGY)
    end
    return nil if format==:double && (team.length<2 || $player.party.count(&:able?)<2)
    return nil unless team.count { |row| row[5] }<=1
    tera=team.find { |row| row[5] }
    if tera
      return nil unless GameData::Item.exists?(:TERAORB) &&
        Battle::AI.method_defined?(:pbRegisterEnemySpecialAction) &&
        Battle.method_defined?(:pbCanTerastallize?)
    end
    return nil unless forms.all? { |i,n| i.is_a?(Integer) && i>=0 && i<team.length && n.is_a?(Integer) && n>=0 }
    party=team.each_with_index.map do |(species,level,ability,moves,gender,tera_type,held_item),index|
      return nil unless GameData::Species.exists?(species) &&
        (!ability || GameData::Ability.exists?(ability)) &&
        (!moves || moves.all? { |id| GameData::Move.exists?(id) })
      out={species:species,level:level,no_tera:!tera_type,tera_type:tera_type}
      out[:gender]=gender if gender
      out[:form]=forms.fetch(index) if forms.key?(index)
      out[:moves]=moves.dup if moves
      out[:item]=held_item if held_item
      out
    end
    trainer=GameData::Trainer.new({id:[type,name,0],trainer_type:type,real_name:name,version:0,
                     items:tera ? [:TERAORB] : [],pokemon:party}).to_trainer
    return nil unless trainer.party.length==team.length
    team.zip(trainer.party).each do |(species,level,ability,moves,gender,tera_type,held_item),foe|
      return nil unless foe.species==species && foe.level==level && (!gender || foe.gender==gender)
      foe.ability=ability if ability
      return nil if ability && foe.ability_id!=ability
      return nil if moves && foe.moves.map(&:id)!=moves
      return nil if held_item && foe.item_id!=held_item
      return nil if tera_type && foe.tera_type!=tera_type
    end
    if tera && !Battle::AI.ancestors.include?(PaldeaGymBattleKit::AceTeraOnly)
      Battle::AI.prepend(PaldeaGymBattleKit::AceTeraOnly)
    end
    return nil unless types.keys.all? { |i| i.is_a?(Integer) && i>=0 && i<trainer.party.length }
    return nil unless forms.all? { |index,form| trainer.party[index].form==form }
    if !types.empty? && !Pokemon.ancestors.include?(PaldeaGymBattleKit::OwnedTypes)
      Pokemon.prepend(PaldeaGymBattleKit::OwnedTypes)
    end
    qualified=types.map { |index,profile| [trainer.party[index],profile] }
    begin
      @in_match=true
      @active_ace=tera ? [tera[0],tera[5]].freeze : nil
      setBattleRule(format.to_s)
      %w[canLose cannotRun noPartner noMoney].each { |rule| setBattleRule(rule) }
      setBattleRule("outcomeVar",0)
      with_owned_types(qualified) do
        PaldeaAndroidGymDuel.play(trainer) do
          style ? style.call(trainer) { TrainerBattle.start_core(trainer) } : TrainerBattle.start_core(trainer)
        end
      end
    ensure
      @active_ace=nil
      @in_match=false
      $game_temp.clear_battle_rules
    end
  end

end

# Scope levels, formats and music to the authored Android gym opponents.
# Runtime activation is separate from compiling the offline candidate.
module PaldeaAndroidGymDuel
  class Drift < StandardError; end
  HOSTS={
    8005=>[:PALDEA_QA_IONO,:PALDEA_QA_IONO_FAN],
    8009=>[:PALDEA_QA_LARRY,:PALDEA_QA_MEDALI_STUDENT,:PALDEA_QA_MEDALI_SCHOOLGIRL],
    8010=>[:PALDEA_QA_TULIP,:PALDEA_QA_ALFORNADA_TRAINER],
    8011=>[:PALDEA_QA_RYME,:PALDEA_QA_MONTENEVERA_TAS,:PALDEA_QA_MONTENEVERA_LANI,:PALDEA_QA_MONTENEVERA_MC_SLEDGE],
    8040=>[:PALDEA_QA_GRUSHA]
  }.transform_values(&:freeze).freeze
  LEADERS=%i[PALDEA_QA_IONO PALDEA_QA_LARRY PALDEA_QA_TULIP PALDEA_QA_RYME PALDEA_QA_GRUSHA].freeze
  TRACKS={
    leader:["Pokemon SV Gym Leader Battle.ogg","Pokemon SV Gym Leader Victory.ogg"],
    trainer:["Blue_Paldea_SV_039.ogg","Blue_Paldea_SV_040.ogg"]
  }.freeze
  THREAD=:mapid_paldea_android_gym_scope
  BUILDING=:mapid_paldea_android_gym_build

  def self.scope
    token=Thread.current[THREAD]
    token if token && $game_map.equal?(token[:map]) && $game_temp.equal?(token[:temp])
  end

  def self.constructing?
    token=scope
    token && token.equal?(Thread.current[BUILDING])
  end

  def self.summary(p)
    [p.species,p.level,p.form,p.ability_id,p.moves.map(&:id),p.tera_type]
  end

  def self.owner?(type)
    id=$game_map&.map_id
    PaldeaIntegrated.approved?(id) && HOSTS.fetch(id,[]).include?(type)
  end

  def self.play(trainer)
    type=trainer.trainer_type
    return nil unless owner?(type) && $game_temp && !$game_temp.player_transferring &&
      !Thread.current[THREAD] && trainer.party && !trainer.party.empty?
    Thread.current[THREAD]={map:$game_map,temp:$game_temp,trainer:trainer,
      group:(LEADERS.include?(type) ? :leader : :trainer),
      roster:trainer.party.map{|mon| summary(mon)},
      money_off:$game_temp.battle_rules["moneyGain"]==false}.freeze
    begin
      yield
    rescue Drift
      pbMessage("A equipe original deste desafio de Paldea não pôde ser carregada.")
      nil
    ensure
      Thread.current[THREAD]=nil
    end
  end

  def self.cue(win)
    s=scope
    return unless s && @tracks
    explicit=win ? $PokemonGlobal&.nextBattleVictoryBGM : $PokemonGlobal&.nextBattleBGM
    return explicit.clone if explicit
    key=win ? "trainerVictory" : (s[:group]==:leader ? "gym" : "trainer")
    custom=BlueMusic.entry("global",key)
    return if custom && !BlueMusic.kanto_factory_pool?(key,custom)
    cue=TRACKS.fetch(s[:group])[win ? 1 : 0]
    return unless @tracks.include?(cue) && BlueMusic.valid_track?(cue)
    RPG::AudioFile.new(win ? "../../Audio/BGM/"+cue : cue,85,100)
  end

  module Campaign
    def active?
      return false if PaldeaAndroidGymDuel.constructing?
      super
    end
  end
  module Story
    def enabled?
      return false if PaldeaAndroidGymDuel.constructing?
      super
    end
  end
  module Creation
    def initialize(*args,**kw,&block)
      s=PaldeaAndroidGymDuel.scope
      return super unless s
      foes=Array(args[4])
      raise Drift unless foes.length==1 && foes.first.equal?(s[:trainer])
      old=Thread.current[BUILDING]
      Thread.current[BUILDING]=s
      begin
        super
      ensure
        Thread.current[BUILDING]=old
      end
      raise Drift unless pbParty(1).map{|p| PaldeaAndroidGymDuel.summary(p)}==s[:roster]
    end
  end
  module Preparation
    def prepare_battle(battle)
      s=PaldeaAndroidGymDuel.scope
      r=super
      if s && s[:money_off] && battle.trainerBattle? && Array(battle.opponent)==[s[:trainer]]
        battle.moneyGain=false
      end
      r
    end
  end
  module Audio
    private
    def pbGetTrainerBattleBGM(*args,**kw)
      PaldeaAndroidGymDuel.cue(false) || super
    end
    def pbGetTrainerBattleBGMFromType(*args,**kw)
      PaldeaAndroidGymDuel.cue(false) || super
    end
    def pbGetTrainerVictoryBGM(*args,**kw)
      PaldeaAndroidGymDuel.cue(true) || super
    end
  end

  def self.bind!(crypto, pins)
    return true if @tracks
    return false unless defined?(BlueCampaign) && defined?(BlueStory) && defined?(BlueMusic) &&
      defined?(Battle) && defined?(BattleCreationHelperMethods) && defined?(PaldeaAndroidPrivateCampaign) &&
      crypto.respond_to?(:sha256)
    files=TRACKS.values.flatten
    exact = files.all? do |name|
      path="Audio/BGM/#{name}"
      hash=pins[path]
      hash.is_a?(String) && /\A[a-f0-9]{64}\z/.match?(hash) &&
        File.file?(path) && !File.symlink?(path) &&
        (5..32_000_000).cover?(File.size(path)) &&
        (data=File.binread(path)).start_with?("OggS") && crypto.sha256(data)==hash
    end
    return false unless exact
    [[BlueCampaign.singleton_class,Campaign],[BlueStory.singleton_class,Story],
     [Battle,Creation],[BattleCreationHelperMethods.singleton_class,Preparation],[Object,Audio]].each do |owner,hook|
      owner.prepend(hook) unless owner.ancestors.include?(hook)
    end
    @tracks=files.freeze
    true
  end
end

# Caller must verify the exact Android-backed Gym/ordinary trainer audio first.
module PaldeaAndroidGymActivation
  def self.bind!(crypto:,native_cue_pins:,approved_copy:)
    return false unless approved_copy.equal?(true) &&
      defined?(PaldeaGymBattleKit) && defined?(PaldeaAndroidGymDuel) && defined?(PaldeaAndroidGymKit)
    return false unless PaldeaAndroidGymDuel.bind!(crypto,native_cue_pins)
    kit=PaldeaGymBattleKit.singleton_class
    kit.prepend(PaldeaAndroidGymKit) unless kit.ancestors.include?(PaldeaAndroidGymKit)
    true
  end
end
module PaldeaLevinciaStream
  H=PaldeaTreasureHunt
  A=H::A
  F=H::F
  MAP=8005
  KEY="paldea.levincia.stream.v1".freeze
  SEQUENCE=[:desk,:street,:marti,:center,:michael,:court,:desk].freeze
  LABELS={
    desk:"Paldea: Levincia livestream registration [QA]",
    street:"Paldea: Mr Walksabout by the gym street [QA]",
    marti:"Paldea: Gym Trainer Marti [QA]",
    center:"Paldea: Mr Walksabout by the Pokemon Center [QA]",
    michael:"Paldea: Gym Trainer Michael [QA]",
    court:"Paldea: Mr Walksabout beside the central court [QA]",
  }.freeze
  PAYOUT=3080
  FAN=:PALDEA_QA_IONO_FAN
  ROSTERS={marti:[[:LUXIO,22].freeze].freeze,
           michael:[[:TYNAMO,22].freeze,[:FLAAFFY,22].freeze].freeze}.freeze

  def self.stage(world)
    stage=(A.current_state(world)[KEY].nil? ? 0 : A.current_state(world)[KEY])
    raise ArgumentError,"Unexpected Levincia stream stage" unless stage.is_a?(Integer) && (0..7).cover?(stage)
    stage
  end

  def self.complete?(world)
    H.briefed?(world) && stage(world)==7
  end

  def self.court_access?(world)
    H.briefed?(world) && stage(world)>=5
  end

  def self.adjacent?(hero,event)
    delta={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}[hero.direction]
    delta && [hero.x+delta[0],hero.y+delta[1]]==[event.x,event.y]
  end

  def self.step(world:,map:,event:,id:,hero:,role:,player:,battle:,heal:)
    return :wrong_owner unless map&.map_id==MAP && LABELS.key?(role) &&
      F.owner?(map,event,id,LABELS.fetch(role)) && adjacent?(hero,event)
    return :briefing_required unless H.briefed?(world)
    current=stage(world)
    return :complete if current==7
    return :earlier_step if SEQUENCE[current]!=role
    return :busy if @busy
    @busy=true
    begin
      snapshot=A.current_state(world)
      cash=player.money
      if ROSTERS.key?(role)
        decision=battle.call(role)
        return :unfinished unless A.current_state(world)==snapshot
        if decision==2
          heal.call(player)
          return :lost_retry
        end
        return :unfinished unless decision==1
      end
      begin
        player.money=cash+PAYOUT if ROSTERS.key?(role)
        world.instance_variable_set(A::STORE,snapshot.merge(KEY=>current+1).freeze)
      rescue StandardError
        player.money=cash if ROSTERS.key?(role)
        return :unfinished
      end
      current+1
    ensure
      @busy=false
    end
  end

  def self.native_fan(role)
    mons=ROSTERS[role]
    return nil unless mons && !BattleCreationHelperMethods.skip_battle? && $game_temp.battle_rules.empty? &&
      mons.all? { |s,_level| GameData::Species.exists?(s) }
    saved=GameData::TrainerType.try_get(FAN)
    flag="PaldeaLevinciaFanQA"
    return nil if saved && !saved.flags.include?(flag)
    unless saved
      return nil unless pbResolveBitmap("Graphics/Trainers/#{FAN}")
      GameData::TrainerType.register({id:FAN,real_name:"Treinador de Ginásio",
                                    gender:0,base_money:140,skill_level:70,flags:[flag]})
    end
    name={marti:"Marti",michael:"Michael"}.fetch(role)
    trainer=GameData::Trainer.new({id:[FAN,name,0],trainer_type:FAN,real_name:name,version:0,
      items:[],pokemon:mons.map { |s,l| {species:s,level:l,gender:0,no_tera:true} }}).to_trainer
    return nil unless trainer.party.map { |p| [p.species,p.level] }==mons
    begin
      %w[single canLose cannotRun noPartner noMoney].each { |key| setBattleRule(key) }
      setBattleRule("outcomeVar",0)
      PaldeaAndroidGymDuel.play(trainer) { TrainerBattle.start_core(trainer) }
    ensure
      $game_temp.clear_battle_rules
    end
  end

  TEXT={
    1=>"Iono: Tá valendo! Ache o diretor Clavell nas ruas de Levincia.",
    2=>"Iono: Achou o diretor na rua! Agora enfrente o Marti.",
    3=>"Iono: Próxima rodada! Procure perto do Centro Pokémon.",
    4=>"Iono: Achou de novo! O Michael vai desafiar você desta vez.",
    5=>"Iono: Hora da última rodada, perto da quadra. Volte à recepção para a transmissão.",
    6=>"Iono: Três acertos! Volte à recepção para encerrar a prova.",
    7=>"Recepção: A prova terminou. A líder espera na quadra de Levincia.",
    lost_retry:"Seu desafiante aguarda. Recupere sua equipe e tente outra vez.",
    earlier_step:"Conclua a rodada anterior da transmissão primeiro.",
  }.freeze

  def self.sync
    return unless $game_map&.map_id==MAP
    expected=H.briefed?($PokemonGlobal) ? SEQUENCE[stage($PokemonGlobal)] : nil
    ids=const_get(:IDS)
    return unless (LABELS.keys-[:desk]).all? { |key| ids[key] && $game_map.events[ids[key]]&.name==LABELS[key] }
    ids.each { |key, id| $game_self_switches[[MAP,id,"B"]]=(expected==key) }
    $game_map.need_refresh=true
  end

  def self.run(id,event,role)
    result=step(world:$PokemonGlobal,map:$game_map,event:event,id:id,hero:$game_player,role:role,
          player:$player,battle:method(:native_fan),heal:->(p) { p.heal_party })
    sync if result.is_a?(Integer)
    pbMessage(TEXT[result]) if TEXT[result]
    result
  end
end

# Levincia's native leader battle, after the full local livestream challenge.
module PaldeaLevinciaIono
  Q=PaldeaLevinciaStream
  A=Q::A
  F=Q::F
  MAP=8005
  STAND=[43,40].freeze
  ACTOR=[43,39].freeze
  NAME="Paldea: Iono at the Levincia battle court [QA]".freeze
  WON="paldea.levincia.iono.won.v1".freeze
  TM="paldea.levincia.iono.volt_switch.v1".freeze
  TRAINER=:PALDEA_QA_IONO
  ITEM=:PALDEA_TM048_VOLT_SWITCH
  WIN=4320
  TEAM=[
    [:WATTREL,23,:WINDPOWER,[:PLUCK,:QUICKATTACK,:SPARK].freeze,0,nil].freeze,
    [:BELLIBOLT,23,:ELECTROMORPHOSIS,[:WATERGUN,:SPARK].freeze,0,nil].freeze,
    [:LUXIO,23,:INTIMIDATE,[:SPARK,:BITE].freeze,1,nil].freeze,
    [:MISMAGIUS,24,:LEVITATE,[:CHARGEBEAM,:HEX,:CONFUSERAY].freeze,1,:ELECTRIC].freeze,
  ].freeze

  def self.badge?(global)
    Q.complete?(global) && A.current_state(global)[WON]==true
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
    return :trial_required unless Q.complete?(global)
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
      return result unless PaldeaLevinciaIono.native_active? && index.odd?
      actor=@battle.battlers[index]
      if actor && actor.species==:MISMAGIUS && actor.tera_type==:ELECTRIC
        if @battle.pbCanTerastallize?(index) && !@battle.pbRegisteredTerastallize?(index)
          @battle.pbRegisterTerastallize(index)
        end
      elsif @battle.pbRegisteredTerastallize?(index)
        @battle.pbUnregisterTerastallize(index)
      end
      result
    end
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
    spec=GameData::Trainer.new({id:[TRAINER,"Iono",0],trainer_type:TRAINER,real_name:"Iono",version:0,
                               items:[:TERAORB],pokemon:party})
    trainer=spec.to_trainer
    return nil unless trainer.party.length==team.length
    team.zip(trainer.party).each do |entry,foe|
      species,level,ability,=entry
      return nil unless foe.species==species && foe.level==level
      foe.ability=ability
      return nil unless foe.ability_id==ability
    end
    Battle::AI.prepend(FinalTeraOnly) unless Battle::AI.ancestors.include?(FinalTeraOnly)
    %w[single canLose cannotRun noPartner noMoney].each { |rule| setBattleRule(rule) }
    setBattleRule("outcomeVar",0)
    begin
      @native_active=true
      PaldeaAndroidGymDuel.play(trainer) { TrainerBattle.start_core(trainer) }
    ensure
      @native_active=false
      $game_temp.clear_battle_rules
    end
  end

  ITEM_FLAG="PaldeaLevinciaVolt Switch".freeze
  def self.prepare_tm
    # Regional aliases avoid the donor's differently named/numbered TMs.
    candidate=GameData::Item.try_get(ITEM)
    return candidate.is_TM? && candidate.move==:VOLTSWITCH &&
           candidate.has_flag?(ITEM_FLAG) if candidate
    return false unless GameData::Move.exists?(:VOLTSWITCH)
    donor=GameData::Item.try_get(:TM021)
    return false unless donor && donor.is_machine?
    GameData::Item.register({id:ITEM,real_name:"MT048",real_name_plural:"MT048",
      real_description:"Ensina o golpe Volt Switch.",move: :VOLTSWITCH,
      pocket:donor.pocket,field_use:3,price:0,sell_price:0,
      consumable:false,flags:[ITEM_FLAG]})
    obj=GameData::Item.try_get(ITEM)
    obj && obj.is_TM? && obj.move==:VOLTSWITCH && obj.has_flag?(ITEM_FLAG)
  end

  COURT_EXIT="Paldea: Exit Iono's court [QA]".freeze

  def self.event?(id,event,label)
    Q::H.briefed?($PokemonGlobal) && $game_map&.map_id==MAP &&
      F.owner?($game_map,event,id,label) && Q.adjacent?($game_player,event)
  end

  def self.court?(id,event)
    event?(id,event,Q::LABELS.fetch(:desk)) && Q.court_access?($PokemonGlobal) &&
      Q.stage($PokemonGlobal)!=6
  end

  def self.leave_court?(id,event)
    event?(id,event,COURT_EXIT) && [$game_player.x,$game_player.y]==[41,44]
  end

  STREET_DOOR="Paldea: Levincia gym door [QA]".freeze
  LOBBY_EXIT="Paldea: Exit Levincia reception [QA]".freeze

  def self.lobby?(id,event)
    event?(id,event,STREET_DOOR) && [$game_player.x,$game_player.y]==[49,53]
  end

  def self.leave_lobby?(id,event)
    event?(id,event,LOBBY_EXIT) && [$game_player.x,$game_player.y]==[114,20]
  end

  def self.register
    flag="PaldeaLevinciaIonoQA"
    existing=GameData::TrainerType.try_get(TRAINER)
    return existing.flags.include?(flag) if existing
    return false unless pbResolveBitmap("Graphics/Trainers/#{TRAINER}") &&
                        pbResolveBitmap("Graphics/Characters/trainer_PALDEA_QA_IONO")
    GameData::TrainerType.register({id:TRAINER,real_name:"Líder de Ginásio",gender:1,
      base_money:180,skill_level:100,flags:[flag]})
    true
  end

  def self.match(id,event)
    return unless event?(id,event,NAME) && [$game_player.x,$game_player.y,$game_player.direction]==[*STAND,8] && Q.complete?($PokemonGlobal) && register
    already=badge?($PokemonGlobal)
    result=challenge(global:$PokemonGlobal,map:$game_map,event:event,id:id,player:$player,
      hero:$game_player,bag:$bag,battle:method(:native),heal:->(p) { p.heal_party },
      compatible:method(:prepare_tm))
    pbMessage("Iono: A Insígnia Elétrica é sua!") if !already && badge?($PokemonGlobal)
    case result
    when :tm_granted then pbMessage("Iono: Leve também a MT048, Volt Switch!")
    when :tm_pending then pbMessage("Iono: Volte quando tiver espaço na Bolsa para a MT048.")
    when :tm_unavailable then pbMessage("Iono: Sua insígnia está registrada. A MT048 ainda não está disponível.")
    when :lost_retry then pbMessage("Iono: Recupere sua equipe e volte a me desafiar.")
    end
    result
  end
end

# Item database is in-memory; restore the regional record after a cold Continue
# before opening the bag, including saves that left Paldea after claiming it.
if defined?(EventHandlers)
  EventHandlers.add(:on_enter_map,:paldea_restore_iono_tm,proc { |_prior|
    gym=PaldeaLevinciaIono
    world=$PokemonGlobal
    gym.prepare_tm if world && gym::A.current_state(world)[gym::TM]==true
  })
end

PaldeaLevinciaStream::IDS={center: 8, court: 10, marti: 7, michael: 9, street: 6}.freeze

module PaldeaAlfornada
  H=PaldeaTreasureHunt
  A=H::A
  F=H::F
  B=PaldeaGymBattleKit
  MID=8010
  KEY="paldea.alfornada.gym.v1"
  GIFT="paldea.alfornada.psychic.v1"
  REWARD=:PALDEA_TM120_PSYCHIC
  LABELS={door:"Alfornada gym reception door",exit:"Exit Alfornada reception",
    clerk:"Alfornada gym reception",dendra:"Dendra and Medicham",
    emily:"Gym Trainer Emily",rafael:"Gym Trainer Rafael",tulip:"Tulip at the Alfornada court"}.freeze
  EMOTIONS={joy:"Alegria",surprise:"Surpresa",anger:"Raiva",excitement:"Empolgação"}.freeze
  SEQUENCES={
    1=>[:joy,:surprise,:anger,:excitement].freeze,
    3=>[:anger,:joy,:excitement,:surprise,:anger,:excitement].freeze
  }.freeze
  STEPS={emily:2,rafael:4,tulip:5}.freeze
  TEAMS={
    emily:["Emily",6020,[[:GOTHORITA,43,nil,nil,1,nil],[:KIRLIA,43,nil,nil,1,nil]]],
    rafael:["Rafael",6020,[[:GRUMPIG,43,nil,nil,0,nil],[:INDEEDEE,43,nil,nil,1,nil],[:MEDICHAM,43,nil,nil,0,nil]]],
    tulip:["Tulip",8100,[
      [:FARIGIRAF,44,:ARMORTAIL,[:CRUNCH,:ZENHEADBUTT,:REFLECT],0,nil],
      [:GARDEVOIR,44,:SYNCHRONIZE,[:PSYCHIC,:DAZZLINGGLEAM,:ENERGYBALL],1,nil],
      [:ESPATHRA,44,:OPPORTUNIST,[:PSYCHIC,:QUICKATTACK,:SHADOWBALL],1,nil],
      [:FLORGES,45,:FLOWERVEIL,[:PSYCHIC,:MOONBLAST,:PETALBLIZZARD],1,:PSYCHIC],
    ]],
  }.transform_values { |name,pay,team| [name,pay,team.map { |mon,lvl,a,m,g,t| [mon,lvl,a,m&.freeze,g,t].freeze }.freeze].freeze }.freeze
  RESPONSE_SECONDS=15

  def self.stage(world)
    n=(A.current_state(world)[KEY].nil? ? 0 : A.current_state(world)[KEY])
    raise ArgumentError,"Invalid Alfornada challenge state" unless n.is_a?(Integer) && n.between?(0,6)
    n
  end

  def self.badge?(world)
    H.briefed?(world) && stage(world)==6
  end

  def self.owner?(map,event,id,role)
    map && map.map_id==MID && LABELS.key?(role) &&
      F.owner?(map,event,id,"Paldea: #{LABELS.fetch(role)} [QA]")
  end

  def self.correct?(expected,response)
    return false unless response.is_a?(Array) && response.length==2
    symbol,elapsed=response
    symbol==expected && elapsed.is_a?(Numeric) && elapsed.finite? && elapsed>=0 && elapsed<=RESPONSE_SECONDS
  end

  def self.step(world:,map:,event:,id:,role:,player:,quiz:,party_ready:,fight:,heal:)
    return :wrong_owner unless owner?(map,event,id,role)
    return :briefing_required unless H.briefed?(world)
    return :busy if @working
    n=stage(world)
    before=A.current_state(world)
    @working=true
    begin
      case role
      when :clerk
        return :already_registered if n>0
        result=:registered
      when :dendra
        prompts=SEQUENCES[n]
        return :wrong_phase unless prompts
        return :no_party unless party_ready.call
        prompts.each do |answer|
          return :wrong_emotion unless correct?(answer,quiz.call(answer))
        end
        result=:set_complete
      else
        return :wrong_phase unless STEPS.key?(role) && STEPS.fetch(role)==n
        return :no_party unless party_ready.call
        name,pay,team=TEAMS.fetch(role)
        verdict=fight.call(role,name,team)
        return :unfinished unless A.current_state(world)==before
        if verdict==2
          heal.call
          return :lost_retry
        end
        return :unfinished unless verdict==1
        cash=player.money
        begin
          player.money=cash+pay
          world.instance_variable_set(A::STORE,before.merge(KEY=>n+1).freeze)
          return :won
        rescue StandardError
          player.money=cash
          return :payout_failed
        end
      end
      return :unfinished unless A.current_state(world)==before
      world.instance_variable_set(A::STORE,before.merge(KEY=>n+1).freeze)
      result
    ensure
      @working=false
    end
  end

  def self.prize(world,bag,register)
    return :no_badge unless badge?(world)
    before=A.current_state(world)
    return :already_claimed if before[GIFT]
    return :unavailable unless register.call
    return :bag_full unless bag.can_add?(REWARD,1)
    pockets=bag.pockets
    snap=Marshal.load(Marshal.dump(pockets))
    count=bag.quantity(REWARD)
    begin
      unless bag.add_all(REWARD,1) && bag.quantity(REWARD)==count+1
        pockets.replace(snap)
        return :bag_full
      end
      world.instance_variable_set(A::STORE,before.merge(GIFT=>true).freeze)
    rescue StandardError
      pockets.replace(snap)
      return :bag_full
    end
    :granted
  end

  def self.native(role,name,team)
    leader=role==:tulip
    type=leader ? :PALDEA_QA_TULIP : :PALDEA_QA_ALFORNADA_TRAINER
    return nil unless B.register(type,type.to_s,leader ? "Líder de Ginásio" : "Treinador de Ginásio",leader ? 1 : 0)
    B.battle(type,name,team,types:leader ? {2=>[:PSYCHIC]} : {})
  end

  def self.clock
    Process.clock_gettime(Process::CLOCK_MONOTONIC)
  end

  def self.prompt(emo)
    start=clock
    names=EMOTIONS.values+["Sair"]
    i=pbMessage("Dendra: expresse #{EMOTIONS.fetch(emo)}. Você tem #{RESPONSE_SECONDS} segundos!",names,names.length)
    return nil unless i && i>=0 && i<EMOTIONS.length
    [EMOTIONS.keys[i],clock-start]
  end

  def self.at?(id,event,key,x,y)
    owner?($game_map,event,id,key) && [$game_player.x,$game_player.y]==[x,y] &&
      PaldeaLevinciaStream.adjacent?($game_player,event)
  end

  def self.door?(id,event,key,x,y)
    [:door,:exit].include?(key) && at?(id,event,key,x,y) && (key==:exit || H.briefed?($PokemonGlobal))
  end

  def self.prepare_tm
    B.machine(REWARD,"PaldeaAlfornadaPsychic","MT120",:PSYCHIC)
  end

  def self.run(id,event,role,x,y)
    return unless at?(id,event,role,x,y)
    world=$PokemonGlobal
    already=badge?(world)
    reply=step(world:world,map:$game_map,event:event,id:id,role:role,player:$player,quiz:method(:prompt),
      party_ready:-> { $player.party.any?(&:able?) },fight:method(:native),heal:-> { $player.heal_party })
    lines={registered:"Registre-se com Dendra para o Exercício do Espectro Emocional na quadra.",
      set_complete:"Dendra: Belo trabalho! Agora vem a batalha desta rodada.",
      wrong_emotion:"Dendra: Tente novamente. A rodada recomeça do início.",
      lost_retry:"O progresso da rodada está salvo. Você pode revanchear esta batalha.",
      no_party:"Traga pelo menos um Pokémon apto.",
      wrong_phase:"Complete primeiro a etapa anterior com Dendra e os treinadores."}
    pbMessage(lines[reply]) if lines.key?(reply) && !(role==:tulip && already)
    if role==:tulip && badge?(world)
      pbMessage("Tulip: A Insígnia Psíquica é sua.") unless already
      result=prize(world,$bag,method(:prepare_tm))
      pbMessage("Recebeu a MT120, Psychic.") if result==:granted
      pbMessage("Volte quando tiver espaço na Bolsa para a MT120.") if result==:bag_full
    end
  end
end

if defined?(EventHandlers)
  EventHandlers.add(:on_enter_map,:paldea_prepare_alfornada_tm,proc { |_prior|
    world=$PokemonGlobal
    PaldeaAlfornada.prepare_tm if world && PaldeaAlfornada::A.current_state(world)[PaldeaAlfornada::GIFT]==true
  })
end
module PaldeaMontenevera
  H=PaldeaTreasureHunt
  A=H::A
  F=H::F
  B=PaldeaGymBattleKit
  MID=8011
  KEY="paldea.montenevera.gym.v1"
  GIFT="paldea.montenevera.shadow_ball.v1"
  MACHINE=:PALDEA_TM114_SHADOW_BALL
  LABELS={door:"Montenevera gym door",exit:"Return to Montenevera stage",
    reception:"Montenevera gym reception",start:"MC Sledge stage welcome",stage_return:"Leave Montenevera court",
    tas:"Tas warm-up",lani:"Lani warm-up",sledge:"MC Sledge warm-up",ryme:"Ryme at the stage"}.freeze
  STEPS={tas:2,lani:3,sledge:4,ryme:5}.freeze
  FOE={
    tas:["Tas",5600,[[:SHUPPET,40,nil,nil,0,nil],[:GREAVARD,40,nil,nil,1,nil]]],
    lani:["Lani",5600,[[:HAUNTER,40,nil,nil,1,nil],[:MISDREAVUS,40,nil,nil,1,nil]]],
    sledge:["MC Sledge",5600,[[:SABLEYE,40,nil,nil,0,nil],[:DRIFBLIM,40,nil,nil,0,nil]]],
    ryme:["Ryme",7560,[
      [:BANETTE,41,:INSOMNIA,[:ICYWIND,:SUCKERPUNCH,:SHADOWSNEAK],0,nil],
      [:MIMIKYU,41,:DISGUISE,[:LIGHTSCREEN,:SHADOWSNEAK,:SLASH],0,nil],
      [:HOUNDSTONE,41,:SANDRUSH,[:PLAYROUGH,:CRUNCH,:PHANTOMFORCE],0,nil],
      [:TOXTRICITY,42,:PUNKROCK,[:DISCHARGE,:HEX,:HYPERVOICE],0,:GHOST],
    ]],
  }.transform_values { |name,pay,team| [name,pay,team.map { |species,lvl,a,m,g,t| [species,lvl,a,m&.freeze,g,t].freeze }.freeze].freeze }.freeze

  def self.stage(world)
    n=(A.current_state(world)[KEY].nil? ? 0 : A.current_state(world)[KEY])
    raise ArgumentError,"Invalid Montenevera gym progress" unless (0..6).cover?(n) && n.is_a?(Integer)
    n
  end

  def self.badge?(world)
    H.briefed?(world) && stage(world)==6
  end

  def self.owned?(map,event,id,key)
    map && map.map_id==MID && LABELS.key?(key) &&
      F.owner?(map,event,id,"Paldea: #{LABELS.fetch(key)} [QA]")
  end

  def self.run(world:,map:,event:,id:,key:,player:,able:,fight:,heal:)
    return :wrong_owner unless owned?(map,event,id,key)
    return :briefing_required unless H.briefed?(world)
    n=stage(world)
    rows=A.current_state(world)
    new_stage=nil
    case key
    when :reception then new_stage=1 if n==0
    when :start then new_stage=2 if n==1
    else
      return :wrong_phase unless STEPS.key?(key) && STEPS.fetch(key)==n
      return :need_two if able.call<2
      return :busy if @working
      begin
        @working=true
        name,pay,team=FOE.fetch(key)
        result=fight.call(key,name,team)
        return :unfinished unless $PokemonGlobal.equal?(world) && $game_map.equal?(map) &&
          $player.equal?(player) && !$game_temp.player_transferring &&
          owned?(map,event,id,key) && A.current_state(world)==rows
        if result==2
          heal.call
          return :lost_retry
        end
        return :unfinished unless result==1
        cash=player.money
        begin
          player.money=cash+pay
          world.instance_variable_set(A::STORE,rows.merge(KEY=>n+1).freeze)
        rescue StandardError
          player.money=cash
          return :payout_failed
        end
        heal.call if key!=:ryme
        return :won
      ensure
        @working=false
      end
    end
    return :wrong_phase unless new_stage
    world.instance_variable_set(A::STORE,rows.merge(KEY=>new_stage).freeze)
    new_stage==1 ? :registered : :ready
  end

  def self.reward(world,bag,register)
    return :no_badge unless badge?(world)
    rows=A.current_state(world)
    return :already_claimed if rows[GIFT]
    return :machine_unavailable unless register.call
    return :no_space unless bag.can_add?(MACHINE,1)
    pockets=bag.pockets
    before=Marshal.load(Marshal.dump(pockets))
    n=bag.quantity(MACHINE)
    begin
      unless bag.add_all(MACHINE,1) && bag.quantity(MACHINE)==n+1
        pockets.replace(before)
        return :no_space
      end
      world.instance_variable_set(A::STORE,rows.merge(GIFT=>true).freeze)
    rescue StandardError
      pockets.replace(before)
      return :no_space
    end
    :granted
  end

  module Crowd
    def pbFaint(*args, &block)
      fainted=respond_to?(:pokemon) && pokemon
      result=super
      PaldeaMontenevera.cheer(@battle,self,fainted)
      result
    end
  end

  def self.with_crowd(trainer)
    old=@cheering
    @cheering=[trainer.party.dup,{}.compare_by_identity]
    yield
  ensure
    @cheering=old
  end

  def self.cheer(battle,battler,fallen)
    session=@cheering
    return unless session && battle && fallen && battler.fainted? &&
      battle.respond_to?(:pbParty) && battle.respond_to?(:battlers)
    opponents,seen=session
    return if seen[fallen] || !battle.pbParty(1).compact.any? { |p| opponents.any? { |owned| owned.equal?(p) } }
    seen[fallen]=true
    victors=battle.battlers.compact.select { |member| member.index.odd?!=battler.index.odd? && !member.fainted? }
    return if victors.empty?
    # Local 2D adaptation of the original crowd cheering after a knockout.
    stat=[:ATTACK,:DEFENSE,:ACCURACY][(seen.length-1)%3]
    raised=victors.select { |member| member.respond_to?(:pbCanRaiseStatStage?) &&
      member.pbCanRaiseStatStage?(stat,member,nil,false) }
    return if raised.empty?
    battle.pbDisplay("A torcida vibrou com a jogada!")
    raised.each { |member| member.pbRaiseStatStage(stat,1,member) }
  end

  def self.native(key,name,team)
    if key==:ryme
      type=:PALDEA_QA_RYME
      return nil unless B.register(type,type.to_s,"Líder de Ginásio",1)
    else
      profile=PaldeaIdentidadesProgramadas::STAGE[key]
      return nil unless profile && profile[1]==name
      type=PaldeaIdentidadesProgramadas.register(profile,money:1)
      return nil unless type
    end
    style=nil
    if key==:ryme
      return nil unless Battle::Battler.method_defined?(:pbFaint) &&
        Battle::Battler.method_defined?(:pbCanRaiseStatStage?) && Battle::Battler.method_defined?(:pbRaiseStatStage)
      Battle::Battler.prepend(Crowd) unless Battle::Battler.ancestors.include?(Crowd)
      style=method(:with_crowd)
    end
    forms=key==:ryme ? {3=>1} : {}
    B.battle(type,name,team,format: :double,forms:forms,style:style)
  end

  def self.at?(id,event,key,x,y)
    owned?($game_map,event,id,key) && [$game_player.x,$game_player.y]==[x,y] &&
      PaldeaLevinciaStream.adjacent?($game_player,event)
  end

  def self.door?(id,event,key,x,y)
    return false unless at?(id,event,key,x,y)
    return true if [:exit,:stage_return].include?(key)
    key==:door && H.briefed?($PokemonGlobal)
  end

  def self.start?(id,event,x,y)
    return false unless at?(id,event,:start,x,y) && H.briefed?($PokemonGlobal)
    action(id,event,:start,x,y) if stage($PokemonGlobal)==1
    return true if stage($PokemonGlobal)>=2
    pbMessage("Registre-se primeiro na recepção do ginásio.")
    false
  end

  def self.prepare_tm
    B.machine(MACHINE,"PaldeaMonteneveraShadow Ball","MT114",:SHADOWBALL)
  end

  def self.action(id,event,key,x,y)
    return unless at?(id,event,key,x,y)
    world=$PokemonGlobal
    before=badge?(world)
    response=run(world:world,map:$game_map,event:event,id:id,key:key,player:$player,
        able:-> { $player.party.count(&:able?) },fight:method(:native),heal:-> { $player.heal_party })
    texts={registered:"Desafio de Montenevera: fale com MC Sledge no palco. Traga dois Pokémon aptos a lutar.",
           ready:"MC Sledge: Tas, Lani e eu vamos aquecer a torcida, nessa ordem.",
           need_two:"Você precisa de dois Pokémon aptos para a batalha em dupla.",
           lost_retry:"Recupere a equipe e tente novamente a partir desta batalha."}
    pbMessage(texts[response]) if texts.key?(response)
    if key==:ryme && badge?(world)
      pbMessage("Ryme: A Insígnia Fantasma é sua!") unless before
      state=reward(world,$bag,method(:prepare_tm))
      pbMessage("Recebeu a MT114, Shadow Ball.") if state==:granted
      pbMessage("Volte quando houver espaço na Bolsa para a MT114.") if state==:no_space
    end
    response
  end
end

if defined?(EventHandlers)
  EventHandlers.add(:on_enter_map,:paldea_montenevera_tm,proc { |_prior|
    world=$PokemonGlobal
    PaldeaMontenevera.prepare_tm if world && PaldeaMontenevera::A.current_state(world)[PaldeaMontenevera::GIFT]==true
  })
end
module PaldeaGlaseado
  H=PaldeaTreasureHunt
  A=H::A
  F=H::F
  B=PaldeaGymBattleKit
  MT=8040
  LOBBY=8041
  KEY="paldea.glaseado.gym.v1"
  GIFT="paldea.glaseado.ice_spinner.v1"
  MACHINE=:PALDEA_TM124_ICE_SPINNER
  TIME=90
  GATES=6
  LABELS={door:"Glaseado gym entrance",exit:"Glaseado gym return",clerk:"Glaseado gym reception",upper:"Glaseado reception upper exit",lobby_high:"Glaseado upper trail door",
    start:"Start Snow Slope Run",finish:"Finish Snow Slope Run",leader:"Grusha at the snow court"}.freeze
  TEAM=[
    [:FROSMOTH,47,:SHIELDDUST,[:BLIZZARD,:BUGBUZZ,:TAILWIND].freeze,1,nil].freeze,
    [:BEARTIC,47,:SNOWCLOAK,[:AQUAJET,:ICICLECRASH,:EARTHQUAKE].freeze,0,nil].freeze,
    [:CETITAN,47,:THICKFAT,[:ICESPINNER,:LIQUIDATION,:ICESHARD].freeze,0,nil].freeze,
    [:ALTARIA,48,:NATURALCURE,[:ICEBEAM,:DRAGONPULSE,:MOONBLAST,:HURRICANE].freeze,1,:ICE].freeze,
  ].freeze

  def self.phase(world)
    n=(A.current_state(world)[KEY].nil? ? 0 : A.current_state(world)[KEY])
    raise ArgumentError,"Invalid Glaseado gym progress" unless n.is_a?(Integer) && n.between?(0,3)
    n
  end

  def self.badge?(world)
    H.briefed?(world) && phase(world)==3
  end

  def self.owned?(map,event,id,role)
    label=LABELS[role]
    label="Snow Slope checkpoint #{role}" if role.is_a?(Integer) && role.between?(1,GATES)
    return false unless map && label
    room=[:clerk,:exit,:upper].include?(role) ? LOBBY : MT
    map.map_id==room && F.owner?(map,event,id,"Paldea: #{label} [QA]")
  end

  def self.clock
    Process.clock_gettime(Process::CLOCK_MONOTONIC)
  end

  def self.elapsed(now,then_value)
    return nil unless now.is_a?(Numeric) && now.finite? && then_value.is_a?(Numeric) && then_value.finite?
    now-then_value
  end

  def self.course(world:,map:,event:,id:,role:,now:)
    return :wrong_owner unless owned?(map,event,id,role)
    return :briefing_required unless H.briefed?(world)
    n=phase(world)
    rows=A.current_state(world)
    if role==:clerk
      return :registered if n>0
      world.instance_variable_set(A::STORE,rows.merge(KEY=>1).freeze)
      return :registered
    end
    return :registration_required if n==0
    return :already_completed if n>=2
    if role==:start
      return :clock_fault unless elapsed(now,now)==0
      @run={world:world,start:now,next:1}
      return :started
    end
    run=@run
    return :not_started unless run && run[:world].equal?(world)
    took=elapsed(now,run[:start])
    unless took && took>=0 && took<=TIME
      @run=nil
      return :time_up
    end
    if role==:finish
      return :missing_flags unless run[:next]==GATES+1
      world.instance_variable_set(A::STORE,rows.merge(KEY=>2).freeze)
      @run=nil
      return :passed
    end
    return :wrong_gate unless role.is_a?(Integer) && role==run[:next]
    run[:next]+=1
    :checkpoint
  end

  def self.clear_course
    @run=nil
  end

  def self.prize(world,bag,compatible)
    return :no_badge unless badge?(world)
    rows=A.current_state(world)
    return :already_claimed if rows[GIFT]
    return :invalid_machine unless compatible.call
    return :bag_full unless bag.can_add?(MACHINE,1)
    pockets=bag.pockets
    original=Marshal.load(Marshal.dump(pockets))
    n=bag.quantity(MACHINE)
    begin
      unless bag.add_all(MACHINE,1) && bag.quantity(MACHINE)==n+1
        pockets.replace(original)
        return :bag_full
      end
      world.instance_variable_set(A::STORE,rows.merge(GIFT=>true).freeze)
    rescue StandardError
      pockets.replace(original)
      return :bag_full
    end
    :granted
  end

  def self.match(world:,map:,event:,id:,player:,ready:,battle:,heal:,bag:,compatible:)
    return :wrong_owner unless owned?(map,event,id,:leader)
    return :course_required unless H.briefed?(world) && phase(world)>=2
    return :busy if @engaged
    @engaged=true
    begin
      unless badge?(world)
        return :no_party unless ready.call
        saved=A.current_state(world)
        verdict=battle.call(TEAM)
        return :unfinished unless A.current_state(world)==saved
        if verdict==2
          heal.call
          return :lost_retry
        end
        return :unfinished unless verdict==1
        cash=player.money
        begin
          player.money=cash+8640
          world.instance_variable_set(A::STORE,saved.merge(KEY=>3).freeze)
        rescue StandardError
          player.money=cash
          return :payout_failed
        end
      end
      prize(world,bag,compatible)
    ensure
      @engaged=false
    end
  end

  def self.prepare_tm
    B.machine(MACHINE,"PaldeaGlaseadoIce Spinner","MT124",:ICESPINNER)
  end

  def self.native(team)
    id=:PALDEA_QA_GRUSHA
    return nil unless B.register(id,id.to_s,"Líder de Ginásio",0)
    B.battle(id,"Grusha",team)
  end

  def self.at?(id,event,key,x,y,standing=false)
    return false unless owned?($game_map,event,id,key) && [$game_player.x,$game_player.y]==[x,y]
    standing ? [event.x,event.y]==[x,y] : PaldeaLevinciaStream.adjacent?($game_player,event)
  end

  def self.gate?(id,event,key,x,y)
    [:door,:exit,:upper,:lobby_high].include?(key) && at?(id,event,key,x,y) && ([:exit,:lobby_high].include?(key) || H.briefed?($PokemonGlobal))
  end

  def self.step(id,event,key,x,y)
    return unless at?(id,event,key,x,y,key.is_a?(Integer) || key==:finish)
    if key==:leader
      already=badge?($PokemonGlobal)
      result=match(world:$PokemonGlobal,map:$game_map,event:event,id:id,player:$player,
         ready:-> { $player.party.any?(&:able?) },battle:method(:native),heal:-> { $player.heal_party },
         bag:$bag,compatible:method(:prepare_tm))
      pbMessage("Grusha: Você ganhou a Insígnia de Gelo.") if !already && badge?($PokemonGlobal)
      pbMessage("Recebeu a MT124, Ice Spinner.") if result==:granted
      pbMessage("Volte quando houver espaço na Bolsa para a MT124.") if result==:bag_full
      pbMessage("Complete primeiro a descida com as bandeiras.") if result==:course_required
      pbMessage("Seu time pode descansar e tentar novamente.") if result==:lost_retry
      return result
    end
    if key==:start && phase($PokemonGlobal)==1
      choice=pbMessage("Atravesse as #{GATES} bandeiras em ordem e chegue à meta em 90 segundos. Começar?",["Sim","Agora não"],2)
      return unless choice==0
    end
    status=course(world:$PokemonGlobal,map:$game_map,event:event,id:id,role:key,now:clock)
    notes={registered:"Inscrição feita. Procure o monitor no topo da descida.",
      registration_required:"Registre-se na recepção antes da descida.",
      time_up:"Tempo esgotado. Volte ao topo para tentar de novo.",
      missing_flags:"Ainda faltam bandeiras. Passe por todas em ordem.",
      passed:"Desafio concluído! Agora você pode batalhar contra Grusha."}
    pbMessage(notes[status]) if notes.key?(status)
    status
  end
end

if defined?(EventHandlers)
  EventHandlers.add(:on_enter_map,:paldea_glaseado_gym,proc { |_prior|
    world=$PokemonGlobal
    PaldeaGlaseado.clear_course if $game_map&.map_id!=PaldeaGlaseado::MT
    PaldeaGlaseado.prepare_tm if world && PaldeaGlaseado::A.current_state(world)[PaldeaGlaseado::GIFT]==true
  })
end
  module PaldeaMedali
  H=PaldeaTreasureHunt
  A=H::A
  F=H::F
  B=PaldeaGymBattleKit
  MAP=8009
  BASE="paldea.medali".freeze
  OPEN=BASE+".registered.v1"
  ORDER=BASE+".secret_menu.v1"
  BADGE=BASE+".larry.won.v1"
  REWARD=BASE+".facade.v1"
  TM=:PALDEA_TM025_FACADE
  FLAG="PaldeaMedaliFacade"
  ANSWER=[:rice,:medium,:crispy,:lemon].freeze
  MENUS=[
    [[:omelet,"Omelete"],[:rice,"Bolinhos de arroz grelhados"],[:steak,"Bife"],[:pasta,"Massa"]],
    [[:small,"Pequena"],[:medium,"Média"],[:large,"Grande"]],
    [[:light,"Levemente tostada, estilo Ember"],[:well,"Bem passada, estilo Flamethrower"],[:crispy,"Extracrocante, estilo Fire Blast"]],
    [[:cheese,"Queijo em pó"],[:lemon,"Limão"],[:plain,"Sem acompanhamento"]],
  ].map { |options| options.map(&:freeze).freeze }.freeze
  PROMPTS=["Qual é o prato?","Qual o tamanho da porção?","Qual é o ponto?","Com qual acompanhamento?"].freeze
  LABEL={
    street_gym:"Medali gym door",gym_exit:"Exit Medali reception",
    street_eatery:"Treasure Eatery entrance",eatery_exit:"Exit Treasure Eatery",
    register:"Medali gym reception",menu:"Waiter at Treasure Eatery",guest:"Office worker at Treasure Eatery",
    court_enter:"Waiter escorts to Larry",court_exit:"Return to Treasure Eatery",
    larry:"Larry in the Treasure Eatery court",santiago:"Santiago the student",gisela:"Gisela the student",
    adara:"Adara the student",stand:"Ice cream stand clue",stairs:"Stairs clue",bird:"Squawkabilly clue",
  }.freeze
  STUDENTS={
    santiago:["Santiago",:PALDEA_QA_MEDALI_STUDENT,[[:DUNSPARCE,34,nil,nil,0,nil].freeze].freeze].freeze,
    gisela:["Gisela",:PALDEA_QA_MEDALI_SCHOOLGIRL,[[:URSARING,34,nil,nil,0,nil].freeze].freeze].freeze,
    adara:["Adara",:PALDEA_QA_MEDALI_SCHOOLGIRL,[[:GUMSHOOS,34,nil,nil,0,nil].freeze,[:GREEDENT,34,nil,nil,0,nil].freeze].freeze].freeze,
  }.freeze
  TEAM=[
    [:KOMALA,35,:COMATOSE,[:YAWN,:SUCKERPUNCH,:SLAM].freeze,1,nil].freeze,
    [:DUDUNSPARCE,35,:SERENEGRACE,[:HYPERDRILL,:DRILLRUN,:GLARE].freeze,1,nil].freeze,
    [:STARAPTOR,36,:INTIMIDATE,[:FACADE,:AERIALACE].freeze,0,:NORMAL].freeze,
  ].freeze
  HINTS={
    guest:"No prato da casa, eu sempre coloco um pouco de limão.",
    santiago:"Preste atenção ao Pokémon azul perto da praça.",
    bird:"Médio! Médio!",
    gisela:"Observe a área escura embaixo da escadaria.",
    stairs:"A placa recomenda deixar o prato bem crocante: estilo Fire Blast.",
    adara:"Tem alguma coisa fora do lugar no cardápio da sorveteria.",
    stand:"Sorvetes de morango, baunilha e... bolinho de arroz grelhado?",
  }.freeze

  def self.owned?(map,event,id,key)
    map && map.map_id==MAP && LABEL.key?(key) && F.owner?(map,event,id,"Paldea: #{LABEL.fetch(key)} [QA]")
  end

  def self.registered?(world)
    H.briefed?(world) && A.current_state(world)[OPEN]==true
  end

  def self.passed?(world)
    registered?(world) && A.current_state(world)[ORDER]==true
  end

  def self.badge?(world)
    passed?(world) && A.current_state(world)[BADGE]==true
  end

  def self.apply(world,map,event,id,key,answers=nil)
    return :wrong_owner unless [:register,:menu].include?(key) && owned?(map,event,id,key)
    return :briefing_required unless H.briefed?(world)
    rows=A.current_state(world)
    if key==:register
      return :already_registered if registered?(world)
      world.instance_variable_set(A::STORE,rows.merge(OPEN=>true).freeze)
      return :registered
    end
    return :registration_required unless registered?(world)
    return :already_passed if passed?(world)
    return :bad_order unless answers==ANSWER
    world.instance_variable_set(A::STORE,rows.merge(ORDER=>true).freeze)
    :passed
  end

  def self.claim(world,bag,machine)
    return :no_badge unless badge?(world)
    rows=A.current_state(world)
    return :already_claimed if rows[REWARD]
    return :machine_unavailable unless machine.call
    return :reward_pending unless bag.can_add?(TM,1)
    pockets=bag.pockets
    before=Marshal.load(Marshal.dump(pockets))
    count=bag.quantity(TM)
    begin
      unless bag.add_all(TM,1) && bag.quantity(TM)==count+1
        pockets.replace(before)
        return :reward_pending
      end
      world.instance_variable_set(A::STORE,rows.merge(REWARD=>true).freeze)
    rescue StandardError
      pockets.replace(before)
      return :reward_pending
    end
    :granted
  end

  def self.battle(world:,map:,event:,id:,role:,player:,fight:,heal:,bag:,machine:)
    return :wrong_owner unless (role==:larry || STUDENTS.key?(role)) && owned?(map,event,id,role)
    return :registration_required unless registered?(world)
    leader=role==:larry
    return :wrong_order if leader && !passed?(world)
    return :busy if @engaged
    begin
      @engaged=true
      rows=A.current_state(world)
      receipt=leader ? BADGE : "#{BASE}.clue.#{role}.won.v1"
      return(leader ? claim(world,bag,machine) : :hint) if rows[receipt]==true
      name,type,team=leader ? ["Larry",:PALDEA_QA_LARRY,TEAM] : STUDENTS.fetch(role)
      result=fight.call(type,name,team)
      return :unfinished unless A.current_state(world)==rows
      if result==2
        heal.call
        return :lost_retry
      end
      return :unfinished unless result==1
      purse=player.money
      begin
        player.money=purse+(leader ? 6480 : 4760)
        world.instance_variable_set(A::STORE,rows.merge(receipt=>true).freeze)
      rescue StandardError
        player.money=purse
        return :payout_failed
      end
      leader ? claim(world,bag,machine) : :hint
    ensure
      @engaged=false
    end
  end

  def self.at?(id,event,key,x,y)
    owned?($game_map,event,id,key) && [$game_player.x,$game_player.y]==[x,y] &&
      ($game_player.x-event.x).abs+($game_player.y-event.y).abs==1
  end

  def self.warp?(id,event,key,x,y)
    return false unless at?(id,event,key,x,y)
    case key
    when :street_gym,:gym_exit,:street_eatery,:eatery_exit then H.briefed?($PokemonGlobal)
    when :court_enter,:court_exit then passed?($PokemonGlobal)
    else false
    end
  end

  def self.role_types(type)
    type==:PALDEA_QA_LARRY ? {1=>[:NORMAL].freeze}.freeze : {}.freeze
  end

  def self.prepare_tm
    B.machine(TM,FLAG,"MT025",:FACADE)
  end

  def self.act(id,event,key,x,y)
    return unless at?(id,event,key,x,y)
    case key
    when :register
      result=apply($PokemonGlobal,$game_map,event,id,key)
      pbMessage("Desafio de Medali: descubra e peça o prato secreto no Treasure Eatery.") if [:registered,:already_registered].include?(result)
    when :menu
      if !registered?($PokemonGlobal)
        pbMessage("Para disputar o desafio, registre-se na recepção do ginásio.")
        return
      end
      answers=MENUS.each_with_index.map do |options,i|
        names=options.map(&:last)+["Cancelar"]
        opt=pbMessage(PROMPTS[i],names,names.length)
        return if opt.nil? || opt<0 || opt>=options.length
        options[opt][0]
      end
      result=apply($PokemonGlobal,$game_map,event,id,key,answers)
      pbMessage(result==:bad_order ? "Esse não é o prato secreto. Você pode tentar novamente." : "Pedido correto! O outro atendente leva você à arena.") if [:passed,:already_passed,:bad_order].include?(result)
    when :larry,*STUDENTS.keys
      type=key==:larry ? :PALDEA_QA_LARRY : STUDENTS.fetch(key)[1]
      label=key==:larry ? "Líder de Ginásio" : "Estudante"
      return unless B.register(type,type.to_s,label,[:gisela,:adara].include?(key) ? 1 : 0)
      already=badge?($PokemonGlobal)
      result=battle(world:$PokemonGlobal,map:$game_map,event:event,id:id,role:key,player:$player,
        fight:->(type,name,team) {
          B.battle(type,name,team,types:role_types(type))
        },heal:-> { $player.heal_party },bag:$bag,machine:method(:prepare_tm))
      pbMessage("Larry: Você ganhou a Insígnia Normal.") if !already && badge?($PokemonGlobal)
      case result
      when :registration_required then pbMessage("Você ainda precisa se inscrever no desafio de Medali.")
      when :hint then pbMessage(HINTS.fetch(key))
      when :lost_retry then pbMessage("Você pode tentar outra vez quando estiver pronto.")
      when :granted then pbMessage("Recebeu a MT025, Facade.")
      when :reward_pending then pbMessage("A insígnia está registrada. Volte quando tiver espaço para a MT.")
      end
    when :guest,:bird,:stairs,:stand
      pbMessage(HINTS.fetch(key)) if registered?($PokemonGlobal)
    end
  end
end


if defined?(EventHandlers)
  EventHandlers.add(:on_enter_map,:paldea_prepare_medali_tm,proc { |_previous|
    world=$PokemonGlobal
    PaldeaMedali.prepare_tm if world &&
      PaldeaMedali::A.current_state(world)[PaldeaMedali::REWARD]==true
  })
end

# frozen_string_literal: true