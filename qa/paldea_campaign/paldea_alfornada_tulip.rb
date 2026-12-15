# Alfornada's two Emotional Spectrum sets and physical trainers.
# Retail scene reference: https://www.youtube.com/watch?v=9XMvB7BNBBc&t=327s.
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
    n=A.current_state(world).fetch(KEY,0)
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
    [:door,:exit].include?(key) && at?(id,event,key,x,y) && H.briefed?($PokemonGlobal)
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
