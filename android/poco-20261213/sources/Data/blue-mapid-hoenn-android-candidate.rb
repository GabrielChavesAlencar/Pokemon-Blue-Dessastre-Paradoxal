# Dormant installed-Windows adapter. No observer, save access, or auto-activation.
raise "Hoenn physical bridge already loaded" if defined?(BlueMapIDHoennBirchPhysical)
# Hoenn scoped bridge: inactive unless an explicit deployed MapID receipt is bound.
# Do not add a loader or claim the runtime/house is installed in this source phase.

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
        (
          if kind == :mother
            delta = {2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}[$game_player.direction]
            delta && [$game_player.x + delta[0],$game_player.y + delta[1]] == [ex,ey]
          else
            [$game_player.x,$game_player.y,$game_player.direction] == [ex,ey+1,8]
          end
        ) &&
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

# FIPS 180-4 fixed-width SHA-1 and SHA-256 for the owned Hoenn native witness.
# mkxp-z's embedded Ruby on the hosted Windows runner has Digest but not
# Digest::SHA256. These helpers are local to QA and never patch stdlib/production.
module BlueMapIDHoennReleaseDigests
  MASK = 0xffffffff
  SHA1_IV = %w[67452301 efcdab89 98badcfe 10325476 c3d2e1f0].map { |word| word.to_i(16) }.freeze
  SHA1_K = %w[5a827999 6ed9eba1 8f1bbcdc ca62c1d6].map { |word| word.to_i(16) }.freeze
  SHA256_IV = %w[6a09e667 bb67ae85 3c6ef372 a54ff53a 510e527f 9b05688c 1f83d9ab 5be0cd19].map { |word| word.to_i(16) }.freeze
  SHA256_K = %w[
    428a2f98 71374491 b5c0fbcf e9b5dba5 3956c25b 59f111f1 923f82a4 ab1c5ed5
    d807aa98 12835b01 243185be 550c7dc3 72be5d74 80deb1fe 9bdc06a7 c19bf174
    e49b69c1 efbe4786 0fc19dc6 240ca1cc 2de92c6f 4a7484aa 5cb0a9dc 76f988da
    983e5152 a831c66d b00327c8 bf597fc7 c6e00bf3 d5a79147 06ca6351 14292967
    27b70a85 2e1b2138 4d2c6dfc 53380d13 650a7354 766a0abb 81c2c92e 92722c85
    a2bfe8a1 a81a664b c24b8b70 c76c51a3 d192e819 d6990624 f40e3585 106aa070
    19a4c116 1e376c08 2748774c 34b0bcb5 391c0cb3 4ed8aa4a 5b9cca4f 682e6ff3
    748f82ee 78a5636f 84c87814 8cc70208 90befffa a4506ceb bef9a3f7 c67178f2
  ].map { |word| word.to_i(16) }.freeze

  def self.blocks(bytes)
    n = bytes.bytesize
    bits = 8 * n
    data = bytes.b + "\x80".b + "\x00".b * ((55 - n) % 64) + [bits >> 32, bits & MASK].pack("N2")
    (0...data.bytesize).step(64) { |offset| yield data.byteslice(offset,64).unpack("N16") }
  end

  def self.rotl(x,n)
    ((x << n) | (x >> (32-n))) & MASK
  end

  def self.rotr(x,n)
    (x >> n) | ((x << (32-n)) & MASK)
  end

  def self.sha1(bytes)
    state = SHA1_IV.dup
    blocks(bytes) do |w|
      (16...80).each { |i| w << rotl(w[i-3] ^ w[i-8] ^ w[i-14] ^ w[i-16],1) }
      a,b,c,d,e = state
      80.times do |i|
        round = i / 20
        f = case round
            when 0 then (b & c) ^ (~b & d)
            when 2 then (b & c) ^ (b & d) ^ (c & d)
            else b ^ c ^ d
            end
        t = (rotl(a,5) + f + e + SHA1_K[round] + w[i]) & MASK
        a,b,c,d,e = t,a,rotl(b,30),c,d
      end
      state = state.zip([a,b,c,d,e]).map { |old,word| (old + word) & MASK }
    end
    state.pack("N*").unpack1("H*")
  end

  def self.sha256(bytes)
    state = SHA256_IV.dup
    blocks(bytes) do |w|
      (16...64).each do |i|
        x,y = w[i-15],w[i-2]
        sigma0 = rotr(x,7) ^ rotr(x,18) ^ (x >> 3)
        sigma1 = rotr(y,17) ^ rotr(y,19) ^ (y >> 10)
        w << ((w[i-16] + sigma0 + w[i-7] + sigma1) & MASK)
      end
      a,b,c,d,e,f,g,h = state
      64.times do |i|
        s1 = rotr(e,6) ^ rotr(e,11) ^ rotr(e,25)
        ch = (e & f) ^ (~e & g)
        t1 = (h + s1 + ch + SHA256_K[i] + w[i]) & MASK
        s0 = rotr(a,2) ^ rotr(a,13) ^ rotr(a,22)
        maj = (a & b) ^ (a & c) ^ (b & c)
        t2 = (s0 + maj) & MASK
        a,b,c,d,e,f,g,h = (t1+t2)&MASK,a,b,c,(d+t1)&MASK,e,f,g
      end
      state = state.zip([a,b,c,d,e,f,g,h]).map { |old,word| (old + word) & MASK }
    end
    state.pack("N*").unpack1("H*")
  end

  def self.self_test!
    vectors = [
      ["".b, "da39a3ee5e6b4b0d3255bfef95601890afd80709",
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"],
      ["abc".b, "a9993e364706816aba3e25717850c26c9cd0d89d",
        "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"],
      ["abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq".b,
        "84983e441c3bd26ebaae4aa1f95129e5e54670f1", "248d6a61d20638b8e5c026930c3e6039a33ce45964ff2167f6ecedd419db06c1"]
    ]
    vectors.each do |bytes,s1,s256|
      raise "Hoenn QA SHA-1 self-test failed" unless sha1(bytes) == s1
      raise "Hoenn QA SHA-256 self-test failed" unless sha256(bytes) == s256
    end
    true
  end
end

module BlueMapIDHoennPhysicalRelease
  module Pilot
  STARTERS = [:TREECKO,:TORCHIC,:MUDKIP].freeze
  def self.metadata
    [[2004,25,6].freeze, {7=>2000,8=>2004,12=>2006,101=>2001}.freeze].freeze
  end

  # This narrow provider has no Hoenn League handlers.
  def self.qa8_league_badges?
    false
  end

  def self.state
    region = $PokemonGlobal&.blue_regions
    return unless region && region["current"] == "HOENN"
    region["hoenn_pilot"] ||= {}
  end
  def self.localized(english, portuguese, *args)
    use_english=$PokemonSystem && $PokemonSystem.respond_to?(:blue_locale) &&
                $PokemonSystem.blue_locale=="en"
    _INTL(use_english ? english : portuguese,*args)
  end
  def self.starter
    flags = state
    return nil unless flags
    chosen = flags["starter"]
    symbol = chosen.to_sym if chosen.is_a?(String) || chosen.is_a?(Symbol)
    STARTERS.include?(symbol) ? symbol : nil
  end
  def self.clock
    progress = state
    return unless progress && !progress["clock_set"]
    now = pbGetTimeNow
    pbMessage(_INTL("Você ajustou o relógio para {1}.", now.strftime("%H:%M")))
    progress["clock_set"] = true
  end
  def self.mother
    flags = state
    return false unless flags
    if flags["pokedex_given"] && !flags["running_shoes_given"]
      unless $player && $player.respond_to?(:has_running_shoes=)
        pbMessage(_INTL("Mãe: Ainda não consigo entregar seus Tênis de Corrida."))
        return false
      end
      $player.has_running_shoes = true
      flags["running_shoes_given"] = true
      pbMessage(_INTL("Mãe: Você recebeu os Tênis de Corrida! Boa viagem por Hoenn!"))
      return true
    end
    if qa6_at_map?(8) && hoenn_hall_registered?(flags) && qa8_league_badges?
      return roaming_report(flags)
    end
    if !flags["clock_set"]
      pbMessage(_INTL("Mãe: Chegamos a Littleroot! Ajuste o relógio do quarto."))
    elsif flags["pokedex_given"]
      pbMessage(_INTL("Mãe: Cuide bem dos seus Pokémon e volte quando quiser!"))
    else
      pbMessage(_INTL("Mãe: O Professor Birch está perto da Rota 101."))
    end
    flags["met_mother"] = true
    true
  end
  def self.home_exit_allowed?
    progress = state
    return false unless progress && $game_map && $game_map.map_id == metadata[1][8]
    !!(progress["clock_set"] && progress["met_mother"])
  end
  def self.home_exit_blocked(x)
    return false unless state && $game_map && $game_map.map_id == metadata[1][8]
    return false unless $game_player && [10, 11].include?(x)
    pbMessage(localized(
      "Set the clock upstairs and talk to Mom before leaving home.",
      "Ajuste o relógio do quarto e fale com sua mãe antes de sair de casa."))
    # If the player stepped onto the threshold, return just one tile inside.
    $game_player.moveto(x, 10) if $game_player.x == x && $game_player.y == 11
    true
  end
  def self.route_birch
    flags = state
    return false unless flags && on_birch_route?
    return false if flags["birch_rescued"] || flags["met_birch"]
    flags["birch_rescue_active"] = true
    return rescue_birch_battle if starter
    pbMessage(_INTL("Birch: Socorro! Um Zigzagoon me persegue! Escolha uma das três Poké Bolas na maleta logo ao norte!"))
    # The player must be able to STEP PAST the entrance trigger to reach
    # the three physical Poké Balls (row 16 in the pinned 20x20 route).
    true
  end
  def self.choose_birch_ball(species)
    flags = state
    return false unless flags && STARTERS.include?(species) && on_birch_route?
    return rescue_birch_battle if starter && !flags["birch_rescued"] &&
                                  !flags["met_birch"] && flags["birch_rescue_active"]
    if starter
      pbMessage(_INTL("Você já escolheu seu Pokémon inicial."))
      return false
    end
    unless flags["birch_rescue_active"]
      pbMessage(_INTL("Há três Poké Bolas na maleta do Professor Birch."))
      return false
    end
    return false unless grant_birch_starter(flags, species)
    hide_starter_balls($game_map)
    rescue_birch_battle
  end
  def self.on_birch_route?
    $game_map && $game_map.map_id == metadata[1][101]
  end
  def self.grant_birch_starter(flags, species)
    player = $player
    return false unless player && !flags.key?("starter") && !flags.frozen?
    return false if @birch_starter_in_progress
    if player.party_full?
      pbMessage(_INTL("Birch: Abra uma vaga na equipe para o Pokémon da maleta."))
      return false
    end

    @birch_starter_in_progress = true
    begin
      name = GameData::Species.get(species).name
      return false unless pbConfirmMessage(_INTL("Escolher {1} para ajudar Birch?", name))
      return false unless $player.equal?(player) && !player.party_full? && on_birch_route? &&
        state.equal?(flags) && flags["birch_rescue_active"] && !flags.key?("starter") && !flags.frozen?
      pokemon = Pokemon.new(species, 5)
      party = player.party
      before = party.length
      return false unless pbAddToPartySilent(pokemon) &&
        party.length == before + 1 && party.last.equal?(pokemon)
      flags["starter"] = species.to_s
      # Legacy saves already held lab balls. Only this new grant sets the flag.
      flags["balls_at_lab_pending"] = true
      committed = true
    ensure
      if !committed && pokemon && party && party.length == before + 1 && party.last.equal?(pokemon)
        party.pop
      end
      @birch_starter_in_progress = false
    end
  end
  def self.rescue_birch_battle
    flags = state
    return false unless flags && starter && flags["birch_rescue_active"] && on_birch_route?
    return false if @birch_battle_in_progress || flags["birch_rescued"] || flags["met_birch"]
    player = $player
    unless player && player.able_pokemon_count > 0
      pbMessage(_INTL("Birch: Traga um Pokémon em condições de batalhar para tentar o resgate."))
      return false
    end
    @birch_battle_in_progress = true
    begin
      setBattleRule("canLose", "cannotRun", "disablePokeballs")
      victory = WildBattle.start(:ZIGZAGOON, 2)
      return false unless $player.equal?(player) && state.equal?(flags)

      player.heal_party
      unless victory == true
        pbMessage(_INTL("Birch: Obrigado por tentar! Volte à entrada da rota quando estiver pronto para tentar de novo."))
        return false
      end
      flags["birch_rescued"] = true
      flags["met_birch"] = true
      flags.delete("birch_rescue_active")
      pbMessage(_INTL("Birch: Obrigado! Visite meu laboratório quando puder."))
      true
    ensure
      @birch_battle_in_progress = false
    end
  end
  def self.hide_starter_balls(map)
    return unless map && starter && !map.equal?(@hidden_starter_ball_map)
    return unless map.map_id == metadata[1][101]
    map.events.each_value do |event|
      event.erase if event.name.start_with?("HN_BirchBag_")
    end
    @hidden_starter_ball_map = map
  end
  def self.qa6_at_map?(source_id)
    _,map_ids=metadata
    $game_map && $game_map.map_id==map_ids[source_id]
  end
  def self.hoenn_hall_registered?(flags)
    flags["hoenn_hall_of_fame"] && $PokemonGlobal.blue_regions.fetch("leagues", []).include?("HOENN")
  end

  private_class_method :grant_birch_starter, :hoenn_hall_registered?
  end
end


# Only this separate, hash-bound manual verification copy may start Hoenn.
module BlueMapIDHoennPhysicalRelease
  ANDROID_CANDIDATE_ONLY = true
  FOLDER = "BlueMapID-Android-Kalos-QA-20261213-1530".freeze
  DOWNLOAD = "/storage/emulated/0/Download".freeze
  READY = "Data/blue-mapid-android-manual-candidate-ready.json".freeze
  STAMP = "Data/blue-mapid-hoenn-android-candidate.json".freeze
  STAMP_SHA256 = "8eb8d8f65d37fb248d4f27f511b7ff3947ec09e820bf4a1853116f4c977f557e".freeze
  FILES = {
    "Data/Map2000.rxdata"=>"6dd4ba07008909d08b64428c379459d635c29e20dd87fe0ddbf38da72ca8ee59",
    "Data/Map2001.rxdata"=>"fb2eca82e3a776b9ee04d28092bdfdd2cf6f502b343cf719ad29d1d665ade0d6",
    "Data/Map2004.rxdata"=>"ab10b34e100d99739d8f5f5f03c3322d718ace036cb60dc65b1f9a001d221240",
    "Data/MapInfos.rxdata"=>"2a45c6a97fb8fd43e3d94fbfe045ce7c9fcbd30632f96f8892405774c0f788cb",
    "Data/PluginScripts.rxdata"=>"f26052741aae78f33ad953350d644d606f1093fdc77417c0899d84a694ec901d",
    "Data/map_connections.dat"=>"dcbba4f59334f24985ce06c3315389c216feb1d03866c2d4c092765193889b70",
    "Data/map_metadata.dat"=>"8e1851fe57d120c565b0d6c00d63613d21dac6094785d69e5f36e375cd009afd",
    "Graphics/Characters/NPC_RSE_Mom.png"=>"d7466ffd212376b72a868556669f8fd2cfa0bcea7cbc8b2455e94c11cdf3ff15",
    "Graphics/Characters/Object_Ball.png"=>"f2e1f57cb9422d37d777d2924e0d54f1cbb95247378036f7416e87b189252220",
    "mkxp.json"=>"40ff0a329f1a4123777ec2987be3f276dd5d3c47510d73eb604cbe0ae1e821ba"
  }.freeze

  def self.ready?
    @android_candidate_ready.equal?(true) && Object.const_defined?(:BlueHoennPilot,false) &&
      Object.const_get(:BlueHoennPilot,false).equal?(Pilot)
  end

  def self.checked_file?(path,sha)
    !File.symlink?(path) && File.lstat(path).file? &&
      File.size(path)>0 && File.size(path)<=128*1024*1024 &&
      BlueMapIDHoennReleaseDigests.sha256(File.binread(path))==sha
  end

  def self.owned_directory?
    return false unless FOLDER == "BlueMapID-Android-Kalos-QA-20261213-1530"
    candidate=File.join(DOWNLOAD,FOLDER)
    return false if File.symlink?(candidate) || !File.lstat(candidate).directory?
    ["Data", READY, STAMP].all? do |relative|
      absolute=File.join(candidate,relative)
      !File.symlink?(relative) && !File.symlink?(absolute) &&
        File.realpath(relative)==File.realpath(absolute) && File.identical?(relative,absolute)
    end
  rescue SystemCallError, ArgumentError
    false
  end

  def self.bind_android_candidate!
    return true if ready?
    return false unless RUBY_PLATFORM.match?(/(?:^|-)linux-android(?:-|$)/) &&
      owned_directory? &&
      !File.exist?("Data/blue-compile-request.txt") &&
      !File.exist?("Data/blue-mapid-android-integrated-build-request.txt") &&
      !File.exist?("Hoenn pilot.json") &&
      !Object.const_defined?(:BlueHoennPilot,false) && !Object.frozen? &&
      defined?(PokemonMapFactory) && !PokemonMapFactory.frozen? &&
      defined?(BlueMapIDLabRegionalStart) && defined?(BlueRegionTravel) &&
      BlueRegionTravel.respond_to?(:installed?) && BlueRegionTravel.installed?
    return false unless defined?(Pilot) && defined?(BlueMapIDHoennBirchPhysical) &&
      defined?(BlueMapIDHoennReleaseDigests) && BlueMapIDHoennReleaseDigests.self_test!
    return false unless checked_file?(READY,"c38d4ce092c14baa177ba31f5d2e0abd510ccbc17119e27cecdd8aa409780e09") &&
      checked_file?(STAMP,STAMP_SHA256) && FILES.all? { |path,digest| checked_file?(path,digest) }
    support=BlueMapIDHoennBirchPhysical
    return false if support.frozen? || Pilot.singleton_class.frozen?
    mom=File.binread("Graphics/Characters/#{support::MOM}.png")
    return false unless mom.bytesize==3075 &&
      BlueMapIDHoennReleaseDigests.sha1("blob #{mom.bytesize}\0".b+mom)==support::MOM_BLOB &&
      FILES.fetch("Graphics/Characters/Object_Ball.png")==support::BALL_DIGEST
    Object.const_set(:BlueHoennPilot,Pilot)
    begin
      unless support.provider_ready?
        Object.send(:remove_const,:BlueHoennPilot)
        return false
      end
      Pilot.singleton_class.prepend(support::ExactGrantRecord)
      PokemonMapFactory.prepend(support::NorthGate)
      support.instance_variable_set(:@bound,true)
      @android_candidate_ready=true
    rescue StandardError
      Object.send(:remove_const,:BlueHoennPilot) if Object.const_defined?(:BlueHoennPilot,false)
      raise
    end
  rescue SystemCallError
    false
  end
end
