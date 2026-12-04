# Hoenn scoped bridge: inactive unless an explicit deployed MapID receipt is bound.
# Do not add a loader or claim the runtime/house is installed in this source phase.
require "digest"

module BlueMapIDHoennBirchPhysical
  REGION="HOENN".freeze
  MAP=2001
  TOWN=2000
  HOME=2004
  MOM="NPC_RSE_Mom".freeze
  MOM_BLOB="e0b2f83cdcd3c95a2160275adece65b8bfebafae".freeze
  STOCK_MAPPING={7=>2000,8=>2004,12=>2006,101=>MAP}.freeze
  SPRITE="Object_Ball".freeze
  BALL_DIGEST="f2e1f57cb9422d37d777d2924e0d54f1cbb95247378036f7416e87b189252220".freeze
  BALLS={TREECKO:[3,6,16],TORCHIC:[4,8,16],MUDKIP:[5,10,16]}.transform_values(&:freeze).freeze
  TOUCHES={1=>[10,18].freeze,2=>[11,18].freeze}.freeze
  LOCK="MAPID_HOENN_BIRCH_OPENING_BOUND_V1".freeze
  FRAME=:blue_mapid_hoenn_physical_birch_attempt
  Attempt=Struct.new(:event,:selector,:flags,:player,keyword_init:true)

  def self.bind!(receipt)
    return false if @bound
    return false unless receipt.is_a?(Hash) && receipt["marker"]==LOCK && receipt["map_id"]==MAP &&
      receipt["proof_branch"]=="hoenn_physical_opening" && receipt["home_and_cold_resume_proved"].equal?(true) &&
      receipt["home_mother_source_proved"].equal?(true) &&
      installed_map_digests?(receipt["map_sha256"]) &&
      donor_mom_valid? &&
      Digest::SHA256.file("Graphics/Characters/Object_Ball.png").hexdigest==BALL_DIGEST &&
      provider_ready? && defined?(PokemonMapFactory)
    BlueHoennPilot.singleton_class.prepend(ExactGrantRecord)
    PokemonMapFactory.prepend(NorthGate)
    @bound=true
  rescue Errno::ENOENT,TypeError
    false
  end

  def self.installed_map_digests?(digests)
    return false unless digests.is_a?(Hash) && digests.keys.sort==[TOWN,MAP,HOME].map(&:to_s).sort
    [TOWN,MAP,HOME].all? do |id|
      expected=digests[id.to_s]
      expected.is_a?(String) && expected.match?(/\A[0-9a-f]{64}\z/) &&
        Digest::SHA256.file(format("Data/Map%03d.rxdata",id)).hexdigest==expected
    end
  end

  def self.donor_mom_valid?
    bytes=File.binread("Graphics/Characters/#{MOM}.png")
    bytes.bytesize==3075 && Digest::SHA1.hexdigest("blob #{bytes.bytesize}\0".b+bytes)==MOM_BLOB
  end

  def self.provider_ready?
    return false unless defined?(BlueMapIDLabRegionalStart) && defined?(BlueHoennPilot)
    runtime=BlueMapIDLabRegionalStart
    return false unless [:prologue_pending?,:prologue_in_progress?,:record_prologue_starter!,
                         :finish_prologue!].all? { |m| runtime.respond_to?(m) }
    return false unless [:state,:metadata,:starter,:route_birch,:choose_birch_ball,:clock,:mother,:home_exit_allowed?,:home_exit_blocked].all? { |m| BlueHoennPilot.respond_to?(m) } &&
      BlueHoennPilot.singleton_class.private_method_defined?(:grant_birch_starter)
    maps=BlueHoennPilot.metadata[1]
    maps.is_a?(Hash) && STOCK_MAPPING.all? { |k,v| maps[k]==v }
  rescue Errno::ENOENT,TypeError,ArgumentError,RuntimeError
    false
  end

  def self.active_route?
    @bound && $game_map && $game_map.map_id==MAP && $game_map.width==20 && $game_map.height==20 &&
      BlueMapIDLabRegionalStart.prologue_in_progress?(REGION) &&
      !!BlueHoennPilot.state
  end

  def self.command?(e,script)
    commands=e.list
    commands && commands.map(&:code)==[355,0] && commands[0].parameters==[script] && commands[1].parameters==[]
  end

  def self.owner(selector)
    return nil unless active_route? && $game_player && !$game_player.through &&
      $game_temp && !$game_temp.player_transferring && !$game_temp.in_battle
    interp=pbMapInterpreter
    return nil unless interp && interp.running?
    e=interp.get_self
    return nil unless e && $game_map.events[e.id].equal?(e) &&
      $game_map.events.keys.sort==[1,2,3,4,5]
    if selector==:touch
      a=TOUCHES[e.id]
      return nil unless a && [e.x,e.y]==a && [$game_player.x,$game_player.y]==a &&
        e.trigger==1 && e.character_name=="" && e.name=="HN_BirchRescue_#{a[0]}" &&
        command?(e,"BlueMapIDHoennBirchPhysical.rescue")
    else
      a=BALLS[selector]
      return nil unless a && [e.id,e.x,e.y]==a && [$game_player.x,$game_player.y,$game_player.direction]==[a[1],a[2]+1,8] &&
        e.trigger==0 && e.character_name==SPRITE && e.name=="HN_BirchBag_#{selector}" &&
        command?(e,"BlueMapIDHoennBirchPhysical.choose(:#{selector})")
    end
    e
  end

  def self.house_owner(kind,x=nil)
    return nil unless @bound && $game_map && $game_map.map_id==HOME && $game_player &&
      !$game_player.through && $game_temp && !$game_temp.player_transferring && !$game_temp.in_battle
    interp=pbMapInterpreter
    return nil unless interp && interp.running?
    e=interp.get_self
    return nil unless e && $game_map.events[e.id].equal?(e) && $game_map.events.keys.sort==[1,2,3,4,5,6]
    case kind
    when :clock,:mother
      id,ex,ey,graphic,name=(kind==:clock ? [5,26,3,"","HN_Clock"] : [6,4,8,MOM,"HN_Mae"])
      return nil unless [e.id,e.x,e.y,e.trigger,e.character_name,e.name]==[id,ex,ey,0,graphic,name] &&
        [$game_player.x,$game_player.y,$game_player.direction]==[ex,ey+1,8] &&
        command?(e,"BlueMapIDHoennBirchPhysical.home_#{kind}")
    when :exit
      return nil unless [10,11].include?(x) && [e.id,e.x,e.y,e.trigger,e.character_name,e.name]==
        [x-7,x,11,1,"","HN_HomeExit_#{x}"] && [$game_player.x,$game_player.y]==[x,10] && $game_player.direction==2
      commands=e.list
      return nil unless commands && commands.map { |c| [c.code,c.indent,c.parameters] }==
        [[111,0,[12,"BlueMapIDHoennBirchPhysical.home_exit_allowed?(#{x})"]],
         [201,1,[0,TOWN,5,9,2,0]],[411,0,[]],
         [355,1,["BlueMapIDHoennBirchPhysical.home_denied(#{x})"]],[412,0,[]],[0,0,[]]]
    else
      return nil
    end
    e
  end

  def self.home_clock
    return false unless house_owner(:clock) && BlueMapIDLabRegionalStart.prologue_in_progress?(REGION)
    flags=BlueHoennPilot.state
    return false unless flags
    BlueHoennPilot.clock
    flags["clock_set"].equal?(true)
  end

  def self.home_mother
    return false unless house_owner(:mother) && BlueMapIDLabRegionalStart.prologue_in_progress?(REGION)
    flags=BlueHoennPilot.state
    return false unless flags
    # The original early dialogue instructs the player to do the clock.
    # That dialogue alone is not the ordered visit receipt.
    clock_ready=flags["clock_set"].equal?(true)
    if clock_ready
      BlueHoennPilot.mother
      flags["met_mother"].equal?(true)
    else
      pbMessage(_INTL("Mãe: Chegamos a Littleroot! Ajuste o relógio do quarto."))
      false
    end
  end

  def self.home_exit_allowed?(x)
    return false unless house_owner(:exit,x)
    return true unless BlueMapIDLabRegionalStart.prologue_in_progress?(REGION)
    BlueHoennPilot.home_exit_allowed?.equal?(true)
  end

  def self.home_denied(x)
    return false unless house_owner(:exit,x) && BlueMapIDLabRegionalStart.prologue_in_progress?(REGION)
    BlueHoennPilot.home_exit_blocked(x)
  end

  def self.rescue
    e=owner(:touch)
    return false unless e && !Thread.current[FRAME]
    pending=BlueMapIDLabRegionalStart.prologue_pending?(REGION)
    return false if pending && BlueHoennPilot.starter # invalid phase, never infer from party
    return false if !pending && !BALLS.key?(BlueHoennPilot.starter)
    Thread.current[FRAME]=Attempt.new(event:e,selector: :touch,flags:BlueHoennPilot.state,player:$player)
    begin
      finish_won(BlueHoennPilot.route_birch)
    ensure
      Thread.current[FRAME]=nil
    end
  end

  def self.choose(species)
    e=owner(species)
    flags=BlueHoennPilot.state if e
    return false unless e && flags && flags["birch_rescue_active"] && !flags.key?("starter") &&
      BlueMapIDLabRegionalStart.prologue_pending?(REGION) && $player && !Thread.current[FRAME]
    frame=Attempt.new(event:e,selector:species,flags:flags,player:$player)
    Thread.current[FRAME]=frame
    begin
      result=BlueHoennPilot.choose_birch_ball(species)
      finish_won(result)
    ensure
      Thread.current[FRAME]=nil
    end
  end

  def self.finish_won(result)
    flags=BlueHoennPilot.state
    return result unless result.equal?(true) && flags && flags["birch_rescued"] && flags["met_birch"]
    return false unless BlueMapIDLabRegionalStart.prologue_in_progress?(REGION) &&
      !BlueMapIDLabRegionalStart.prologue_pending?(REGION)
    BlueMapIDLabRegionalStart.finish_prologue!(REGION).equal?(true)
  end

  def self.north_locked?(y)
    y.is_a?(Integer) && y<0 && !!active_route?
  end

  module NorthGate
    def isPassableFromEdge?(x,y)
      return false if BlueMapIDHoennBirchPhysical.north_locked?(y)
      super
    end
  end

  module ExactGrantRecord
    def route_birch
      return super unless BlueMapIDHoennBirchPhysical.active_route?
      frame=Thread.current[BlueMapIDHoennBirchPhysical::FRAME]
      return false unless frame && frame.selector==:touch &&
        frame.event.equal?(BlueMapIDHoennBirchPhysical.owner(:touch))
      super
    end

    def choose_birch_ball(species)
      return super unless BlueMapIDHoennBirchPhysical.active_route?
      frame=Thread.current[BlueMapIDHoennBirchPhysical::FRAME]
      return false unless frame && frame.selector==species &&
        frame.event.equal?(BlueMapIDHoennBirchPhysical.owner(species))
      super
    end

    def rescue_birch_battle
      return super unless BlueMapIDHoennBirchPhysical.active_route?
      frame=Thread.current[BlueMapIDHoennBirchPhysical::FRAME]
      # choose_birch_ball erases the chosen event before it calls the fight;
      # the verified frame was established before that physical state change.
      return false unless frame && frame.flags.equal?(state) && frame.player.equal?($player) &&
        !BlueMapIDLabRegionalStart.prologue_pending?("HOENN")
      super
    end

    private
    def grant_birch_starter(flags,species)
      frame=Thread.current[BlueMapIDHoennBirchPhysical::FRAME]
      return super unless frame || BlueMapIDHoennBirchPhysical.active_route?
      return false unless frame # reject direct legacy/menu callbacks inside a new, bound prologue
      event=BlueMapIDHoennBirchPhysical.owner(species)
      return false unless frame.selector==species && frame.event.equal?(event) && frame.flags.equal?(flags) &&
        frame.player.equal?($player) && BlueMapIDLabRegionalStart.prologue_pending?("HOENN")
      old=$player.party.dup
      ok=super
      return false unless ok.equal?(true)
      current=$player.party
      mon=current.last
      # This object must be the native grant from this frame, before the rescue battle.
      return false unless mon && mon.species==species && mon.level==5 &&
        current.length==old.length+1 && old.zip(current).all? { |a,b| a.equal?(b) } &&
        flags["starter"]==species.to_s
      # A failed handoff cannot start the fight or grant a second copy. Never repair by
      # guessing the starter from the existing party; this must be raised in native QA.
      BlueMapIDLabRegionalStart.record_prologue_starter!("HOENN",mon).equal?(true)
    end
  end
end
