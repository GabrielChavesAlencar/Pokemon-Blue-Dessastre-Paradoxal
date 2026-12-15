# Levincia's three sightings and two fan battles, adapted to physical 2D interactions.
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
    stage=A.current_state(world).fetch(KEY,0)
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
      TrainerBattle.start_core(trainer)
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
