# Inactive sidecar. No top-level effects; only the temporary hosted bootstrap calls run.
module BlueMapIDKantoPlaytestQA
  REF = "refs/heads/qa/mapid-kanto-route-load-native".freeze
  REPO = "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal".freeze
  HP = { POTION: 20, SUPERPOTION: 60, HYPERPOTION: 120 }.freeze
  DIRS = {2=>[0,1], 4=>[-1,0], 6=>[1,0], 8=>[0,-1]}.freeze

  def self.need(ok, why)
    raise "Kanto native QA: #{why}" unless ok
    ok
  end

  # Only visual callbacks are substituted. All inventory, healing, party,
  # battler, teach-move, and travel operations use the running game's methods.
  class VisualSink
    def pbDisplay(*); end
    def pbDisplayMessage(*); end
    def pbClearAnnotations; end
    def pbHardRefresh; end
    def pbRefresh; end
    def pbHPChanged(*); end
    def pbUpdate; end
  end

  class MenuView
    attr_reader :hidden
    def pbHideMenu; @hidden = true; end
    def pbShowMenu; @hidden = false; end
  end

  def self.with_confirmed_teaching
    methods = [:pbMessage,:pbConfirmMessage].to_h do |name|
      original = Object.instance_method(name)
      original = original.super_method until original.nil? || original.owner == Object
      need(original, "stock message callback missing")
      [name, original]
    end
    begin
      Object.send(:define_method, :pbMessage) { |*a,&b| b&.call; nil }
      Object.send(:define_method, :pbConfirmMessage) { |*a,&b| b&.call; true }
      yield
    ensure
      methods.each { |name, original| Object.send(:define_method, name, original) }
    end
  end

  def self.possible(item)
    need($bag.quantity(item) == 0 && $bag.add(item) && $bag.quantity(item) == 1,
         "fixture inventory is not isolated: #{item}")
  end

  def self.field_potion(item, amount, hp, expected)
    pokemon = Pokemon.new(:BLISSEY, 80)
    pokemon.hp = hp == :full ? pokemon.totalhp : (hp == :cap ? pokemon.totalhp - 6 : hp)
    before = pokemon.hp
    possible(item)
    accepted = with_confirmed_teaching { pbUseItemOnPokemon(item, pokemon, VisualSink.new) }
    need(!!accepted == expected && pokemon.hp == before + amount &&
         $bag.quantity(item) == (expected ? 0 : 1), "field #{item}/#{hp} drift")
    $bag.remove(item) unless expected
  end

  def self.battle_potion(item, amount, hp, expected, on_bench)
    target = Pokemon.new(:BLISSEY, 80)
    user = on_bench ? Pokemon.new(:PIKACHU, 20) : target
    party = on_bench ? [user,target] : [target]
    scene = VisualSink.new
    battle = Battle.new(scene, party, [Pokemon.new(:RATTATA, 10)], $player, nil)
    battle.send(:pbCreateBattler, 0, user, 0)
    battler = battle.battlers.fetch(0)
    idx = on_bench ? 1 : 0
    before = hp == :full ? target.totalhp : (hp == :cap ? target.totalhp - 6 : hp)
    if on_bench
      target.hp = before
    else
      battler.hp = before
    end
    need(target.hp == before && battle.pbFindBattler(idx,0) == (on_bench ? nil : battler),
         "native bench/active setup drift")
    possible(item)
    need(battle.pbRegisterItem(0,item,idx) && $bag.quantity(item) == 0,
         "native battle did not reserve one item")
    battle.send(:pbUseItemOnPokemon,item,idx,battler)
    need(target.hp == before + amount && (on_bench || battler.hp == target.hp) &&
         $bag.quantity(item) == (expected ? 0 : 1) &&
         (battle.choices[0][1].nil? == expected), "battle #{item}/#{hp}/bench=#{on_bench} drift")
    $bag.remove(item) unless expected
  end

  def self.potions
    need(BlueCampaign::FIXED_POTION_HP == HP, "unexpected loaded potion cap table")
    HP.each do |item,amount|
      [[61,amount,true],[:cap,6,true],[0,0,false],[:full,0,false]].each do |hp,gain,used|
        field_potion(item,gain,hp,used)
        [false,true].each { |bench| battle_potion(item,gain,hp,used,bench) }
      end
    end
    { "field"=>12,"battle_active"=>12,"battle_bench"=>12,"amounts"=>[20,60,120] }
  end

  def self.can_see_flash?
    MenuHandlers.each_available(:pause_menu) do |key,_hash,_label|
      return true if key == :blue_kanto_flash
    end
    false
  end

  def self.flash
    item = GameData::Item.get(:HMFLASH)
    need(item.is_HM? && item.move == :FLASH && item.pocket == 9 &&
         !item.consumed_after_use? && GameData::Item.get(:HM05).move == :WATERFALL &&
         GameData::Item.get(:TM70).field_use == 5, "native machine semantics differ")
    [:HMFLASH,:HM05,:TM70].each { |id| possible(id) }
    pupil = Pokemon.new(:VOLTORB,20)
    pupil.moves.replace([Pokemon::Move.new(:TACKLE)])
    need(pupil.compatible_with_move?(:FLASH), "compiled Voltorb is incompatible")
    with_confirmed_teaching do
      need(pbUseItemOnPokemon(:HMFLASH, pupil, VisualSink.new) && pupil.hasMove?(:FLASH) &&
           $bag.quantity(:HMFLASH)==1, "native party machine did not teach HMFLASH")
    end
    voltorb = Pokemon.new(:VOLTORB,20)
    voltorb.moves.replace([Pokemon::Move.new(:TACKLE)])
    $player.party.replace([voltorb])
    mid = BlueKantoPilot.kanto_map_id(90)
    need(mid == 350, "wrong Rock Tunnel native identity")
    $map_factory.setup(mid)
    # This is the exact stable K04 engine probe's initial dark point, used
    # only as isolated setup (not a claimed natural traversal).
    $game_player.moveto(24,7)
    need($game_map.metadata&.dark_map && $game_map.valid?(24,7), "tunnel fixture not dark")
    scene = Scene_Map.new
    $scene = scene
    begin
      scene.send(:createSpritesets)
      dark = $game_temp.darkness_sprite
      unless dark && !dark.disposed?
        EventHandlers.trigger(:on_map_or_spriteset_change,scene,false)
        dark = $game_temp.darkness_sprite
      end
      need(dark && !dark.disposed? && dark.radius < dark.radiusMax && !$PokemonGlobal.flashUsed,
           "native darkness not available")
      need(!can_see_flash? && !pbCanUseHiddenMove?(voltorb,:FLASH,false), "Flash without Thunder")
      flags = $PokemonGlobal.blue_regions
      need(BlueRegions.award(flags,"KANTO","BOULDER") &&
           !can_see_flash? && !pbCanUseHiddenMove?(voltorb,:FLASH,false), "Boulder substitutes Thunder")
      need(BlueRegions.award(flags,"KANTO","THUNDER"), "failed granting fixture Thunder")
      need($bag.remove(:HMFLASH) && !can_see_flash? &&
           !pbCanUseHiddenMove?(voltorb,:FLASH,false) && $bag.add(:HMFLASH),
           "Waterfall or TM70 substitutes Flash")
      command = nil
      MenuHandlers.each_available(:pause_menu) { |key,hash,_| command = hash if key == :blue_kanto_flash }
      need(command && pbCanUseHiddenMove?(voltorb,:FLASH,false), "no field action for unequipped Flash")
      radius = dark.radius
      menu = MenuView.new
      before = $stats.flash_count
      need(command.fetch("effect").call(menu) && menu.hidden && $PokemonGlobal.flashUsed &&
           dark.radius > radius && dark.radius == dark.radiusMax && $stats.flash_count == before + 1,
           "actual native Flash lighting did not run")
      need(!can_see_flash? && !voltorb.hasMove?(:FLASH) &&
           [:HMFLASH,:HM05,:TM70].all? { |id| $bag.quantity(id) == 1 },
           "Flash consumed a cartridge, changed unequipped moves, or remained usable")
      { "dark_map"=>mid,"radius"=>[radius,dark.radius],"native_effect"=>true,
        "thunder_required"=>true,"waterfall_preserved"=>true,"moves_unchanged"=>true }
    ensure
      scene.send(:disposeSpritesets) if scene.respond_to?(:disposeSpritesets,true)
    end
  end

  # Query actual map passability with occupied cells, no ledges or transfers.
  def self.dry_search(anchor)
    map = $game_map
    need(map.valid?(*anchor), "route approach anchor outside compiled map")
    hops = {anchor=>nil}
    queue = [anchor]
    cursor = 0
    while cursor < queue.size
      current = queue[cursor]
      cursor += 1
      DIRS.each do |dir,(dx,dy)|
        goal = [current[0]+dx,current[1]+dy]
        next if hops.key?(goal) || !map.valid?(*goal) || map.terrain_tag(*goal).ledge
        next if map.events.values.any? { |e| e.at_coordinate?(*goal) }
        $game_player.moveto(*current)
        next unless $game_player.passable?(*current,dir)
        hops[goal] = [current,dir]
        queue.push(goal)
      end
    end
    hops
  end

  def self.route(config, proof, saves, nonce)
    row = config.fetch("connection")
    need(row.is_a?(Array) && row[0]==348 && row[1]=="S" && row[3]==352 && row[4]=="N",
         "wrong compiled connection")
    $player.party.replace([:BULBASAUR,:CHARMANDER,:SQUIRTLE,:PIKACHU,:PIDGEY,:RATTATA].map { |id| Pokemon.new(id,20) })
    $game_system.encounter_disabled = true
    $map_factory.setup(348)
    need($game_map.height==90, "wrong Route 10 geometry")
    width = $game_map.width
    paths = dry_search([8,68])
    $map_factory.setup(352)
    dest_width = $game_map.width
    $map_factory.setup(348)
    end_point = (0...width).filter_map do |x|
      from,to = [x,89], [x+row[5]-row[2],0]
      next unless paths[from] && to[0].between?(0,dest_width-1)
      $game_player.moveto(*from)
      next unless $game_player.passable?(*from,2)
      $map_factory.setup(352)
      $game_player.moveto(*to)
      yes = $game_player.passable?(*to,8)
      $map_factory.setup(348)
      [from,to] if yes
    end.first
    need(end_point, "no reciprocal dry crossing on the compiled seam")
    from,to = end_point
    chain = []
    point = from
    while (prev = paths.fetch(point))
      chain.unshift([prev[1],[348,*point]])
      point = prev[0]
    end
    n = [chain.size,16].min
    need(n>0, "no native approach to the seam")
    start = chain.length==n ? [348,*point] : chain[chain.length-n-1][1]
    chain = chain.last(n)
    $game_player.moveto(*start[1..2])
    $game_player.direction = 2
    $game_player.refresh
    scene = Scene_Map.new
    $scene = scene
    scene.send(:createSpritesets)
    music = config.fetch("music")
    absent=["__NO_MAP_CUE__",0,100]
    silent=music.values.all? { |value| value==absent }
    need(silent || music.values.none? { |value| value==absent }, "mixed audio witness")
    pbBGMStop if silent
    $game_map.autoplay
    fixtures = 16.times.map do |i|
      forward = i.even?
      a,b = forward ? [[348,*from],[352,*to]] : [[352,*to],[348,*from]]
      { :start=>i.zero? ? start : a, :from=>a, :to=>b, :direction=>forward ? 2 : 8,
        :approach=>i.zero? ? chain : [], :expected_audio=>music.fetch(b[0].to_s) }
    end
    BlueMapIDKantoRouteProbe.run!(proof:proof,saves:saves,revision:config.fetch("revision"),
      geometry:config.fetch("geometry"),nonce:nonce,label:config.fetch("label"),fixtures:fixtures)
  ensure
    scene.send(:disposeSpritesets) if scene && scene.respond_to?(:disposeSpritesets,true)
  end

  def self.run(phase=nil)
    need(ENV["GITHUB_ACTIONS"]=="true" && ENV["RUNNER_OS"]=="Windows" &&
         ENV["RUNNER_ENVIRONMENT"]=="github-hosted" && ENV["GITHUB_REPOSITORY"]==REPO &&
         ENV["GITHUB_REF"]==REF && ENV["BLUE_MAPID_KANTO_PLAYTEST_AUTHORIZED"]=="1" && !$DEBUG,
         "disposable hosted scope only")
    phase&.call("owned_scope")
    require "json"
    phase&.call("json_ready")
    proof = File.realpath(ENV.fetch("BLUE_MAPID_KANTO_PLAYTEST_PROOF"))
    root = File.realpath(ENV.fetch("RUNNER_TEMP"))
    saves = File.realpath(ENV.fetch("BLUE_MAPID_KANTO_PLAYTEST_SAVES"))
    norm = ->(p) { p.tr("\\","/").downcase }
    need(norm.call(proof).start_with?(norm.call(root)+"/") &&
         norm.call(saves).start_with?(norm.call(proof)+"/") &&
         norm.call(saves)==norm.call(File.realpath(SaveData::SAVE_DIR)) &&
         Dir.empty?(saves) && SaveData.get_newest_save_slot.nil?, "owned empty profile required")
    phase&.call("profile_ready")
    config = JSON.parse(File.binread(File.join(proof,"plan.json"),32768))
    nonce = config.fetch("nonce")
    need(nonce.is_a?(String) && /\A[a-f0-9]{32}\z/.match?(nonce) &&
         nonce==ENV["BLUE_MAPID_KANTO_PLAYTEST_NONCE"], "wrong receipt nonce")
    is_route = config.fetch("mode")=="route"
    BlueMapIDKantoRouteProbe.install! if is_route
    need(BlueRegionStart.request_initial("KANTO"), "Kanto native start unavailable")
    phase&.call("initial_region_requested")
    Game.start_new
    phase&.call("new_game_returned")
    need($PokemonGlobal.blue_regions["current"]=="KANTO" && $player.party.empty?,
         "native start did not reach fresh Kanto")
    if is_route
      route(config,proof,saves,nonce)
    else
      need(config.fetch("mode")=="mechanics", "unrecognized mode")
      phase&.call("before_potions")
      potions_result=potions
      phase&.call("after_potions")
      flash_result=flash
      phase&.call("after_flash")
      output = { "nonce"=>nonce, "revision"=>config.fetch("revision"),
                 "potions"=>potions_result, "flash"=>flash_result, "save_created"=>false }
      need(Dir.empty?(saves) && SaveData.get_newest_save_slot.nil?, "unexpected save creation")
      File.open(File.join(proof,"mechanics.json"),"wbx") { |out| out.write(JSON.generate(output)+"\n") }
    end
    need(Dir.empty?(saves), "fixture created a save")
    exit
  end
end
