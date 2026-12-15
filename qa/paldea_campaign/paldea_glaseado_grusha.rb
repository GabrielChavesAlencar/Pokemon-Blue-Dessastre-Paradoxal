# Glaseado: authentic timed checkpoint order, implemented as a local 2D mountain course.
# Retail source: https://www.youtube.com/watch?v=yOmnC1WVp2g .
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
    n=A.current_state(world).fetch(KEY,0)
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
    [:door,:exit,:upper,:lobby_high].include?(key) && at?(id,event,key,x,y) && H.briefed?($PokemonGlobal)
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
