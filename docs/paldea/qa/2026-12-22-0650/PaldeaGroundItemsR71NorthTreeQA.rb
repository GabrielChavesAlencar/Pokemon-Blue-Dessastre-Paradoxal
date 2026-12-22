# frozen_string_literal: true
# Future Paldea L6 bench: extends R18 without changing existing event IDs. Loading this file alone adds zero items.
module PaldeaGroundItemsR16QA
  ROOT = "/storage/emulated/0/Download/BlueMapID-Paldea-OFFLINE-QA-westroad00a1"
  PREFIX = "Paldea02-20261219-8f61-"
  ITEMS_DATA = "Data/items.dat"
  ITEMS_SHA = "abfc97dafad3dce891dfaffebc4b0304700b58b10dfde688b15174af4357daf7"
  ASSET = "Graphics/Characters/Object ball.png"
  ASSET_SHA = "749ce201df023237c76a5a1621ff21aa474ae04f6f6cb50aa051e43afe10fc7d"
  SOURCE_MAPS = {
    8020 => ["Data/blue-paldea-campaign-android/Map8020.rxdata", "02ec9c598faab1b1149162498f123f04b3620f5cddd0979db3621fdeff507a3d"].freeze,
    8014 => ["Data/blue-paldea-opening/Map8014.rxdata", "8b8b05425be11f36cef1a190e3d78fc67c303f8ed9edbb6185863eb658dd41b6"].freeze,
    8021 => ["Data/blue-paldea-campaign-android/Map8021.rxdata", "47a3d9f80d635aee61c466f84e3f9616ae86b87d311419af3fac31b6d93398f8"].freeze,
    8023 => ["Data/blue-paldea-campaign-android/Map8023.rxdata", "2a9100ba2860c106d3d08efb5d119d35ccef9db4f05aafd2af5c7a409f88c5f7"].freeze,
    8013 => ["Data/blue-paldea-opening/Map8013.rxdata", "38cd8c5f0c66a03da707162e747d1bb219ef61a88ee15a413ea3328b52d512d0"].freeze,
    8038 => ["Data/blue-paldea-campaign-android/Map8038.rxdata", "0ecafd4e652b3015aced36d3aca511b0a060f21e1f49fb9bc0f207c59765b656"].freeze,
    8022 => ["Data/blue-paldea-campaign-android/Map8022.rxdata", "1f6a13dde66b8fa7d004fb8b6248c097dfd55fadb3587a086d0308481b7a30c0"].freeze,
    8026 => ["Data/blue-paldea-campaign-android/Map8026.rxdata", "ffc76ce0a127e451b291e1c5ecd2d89b9b980e58f25087ce2cee018cd87e8117"].freeze,
    8000 => ["Data/blue-paldea-opening/Map8000.rxdata", "c45b063670128ed084d041bc810d8ad46ce7ea296b18b88399557fa4973b8aff"].freeze,
    8001 => ["Data/blue-paldea-opening/Map8001.rxdata", "8fe17f6b782446e4a94c8e4faeb7c1d6bfd032f73ccc0ab6657b9c7c6ce740fe"].freeze,
    8028 => ["Data/blue-paldea-opening/Map8028.rxdata", "a27fb471bd53fb6ff456e805ca0eac5362b4bf9e8d46e93d372379db3b289a52"].freeze,
    8025 => ["Data/blue-paldea-campaign-android/Map8025.rxdata", "7c5f011361e1a6d1b0c2d1d6fec28e710110d6ab3285677c29acd08395e3ab1b"].freeze,
    8012 => ["Data/blue-paldea-opening/Map8012.rxdata", "364b49bb68a227edd382f64ec1904127822e56e3d5d0945d444da9435f5d6673"].freeze,
    8005 => ["Data/blue-paldea-campaign-android/Map8005.rxdata", "8ad8b7a2887be83b32427438e86c86d9a4a8f75f5dd8b746f35134787a0f9201"].freeze,
    8017 => ["Data/blue-paldea-campaign-android/Map8017.rxdata", "ddff1bbe67e4cab3c163656774006aa319827705602614bc1a1ba585002befdf"].freeze,
    8009 => ["Data/blue-paldea-campaign-android/Map8009.rxdata", "bd847a29f8c1b398d4b6b5ca1caa0778ca464e92ffd5d0f43962301203ecb521"].freeze,
    8039 => ["Data/blue-paldea-campaign-android/Map8039.rxdata", "849b43717442164f1d91509dbb837301c2f4eb7a41b16d4702b909e16a88278b"].freeze,
    8010 => ["Data/blue-paldea-campaign-android/Map8010.rxdata", "e108d9ca90050cbba4bacf3b1289db8c49cc25994c30cb0a00f5555ff5ac8cef"].freeze,
    8007 => ["Data/blue-paldea-opening/Map8007.rxdata", "3484d0db2956a9a5bb94d9ff04ce0982e7126f6df0815cad0c545dda34131a4f"].freeze,
    8004 => ["Data/blue-paldea-opening/Map8004.rxdata", "0813cd7cd61418c80f7773e5cc9dadc03854d7c1cfc4b749af507dc0bf16bb45"].freeze,
    8024 => ["Data/blue-paldea-campaign-android/Map8024.rxdata", "c24be947f5ebea1fa28bb757bbfe47df291ca791d149b8827e6fee277ea7acdc"].freeze,
    8034 => ["Data/blue-paldea-opening/Map8034.rxdata",
      "7dc79540c550c035a21ad8c9705d4310d848f4083fc942a404a6d7d413e151c6"].freeze,
    8006 => ["Data/blue-paldea-opening/Map8006.rxdata",
      "83cb7a3bca5583b9d604db97ed02015f68380b010c2759cdac76c4ada415c7e4"].freeze,
    8002 => ["Data/blue-paldea-opening/Map8002.rxdata",
      "cf67d884af2f1102ccc9aae296289b20d093a219c243b64c3b28613560bf6f10"].freeze,
    8003 => ["Data/blue-paldea-opening/Map8003.rxdata",
      "260f5fd084a4bcbc79984ff45af2a466f9cfad198e9b2b4dc4622dc5e4806748"].freeze,
    8018 => ["Data/blue-paldea-opening/Map8018.rxdata",
      "154aa0166136e6bc784656ff73c87f991c13f12e42605e0ccfee0d7e887f01c7"].freeze
  }.freeze
  GRAPHIC = "Object ball"
  RUNTIME_KEY = :paldea_ground_items_r16_qa_busy
  # Only records with explicit quantity plus one exact compiled ID enter this registry.
  # The registry grants no permission and contains no spawn coordinates.
  REGISTRY = {
    220639 => [8024,6520,:HEALBALL,3,false].freeze,
    220640 => [8024,6521,:ETHER,1,false].freeze,
    220277 => [8009,6500,:TM074,1,false].freeze,
    220146 => [8006,6510,:TM130,1,false].freeze,
    219894 => [8023,6490,:TM024,1,false].freeze,
    220189 => [8020,6480,:TM004,1,false].freeze,
    217741 => [8012,6470,:POTION,1,false].freeze,
    247636 => [8020,6460,:ENERGYPOWDER,1,false].freeze,
    220485 => [8020,6461,:BURNHEAL,1,false].freeze,
    218734 => [8014,6450,:HEALBALL,1,false].freeze,
    218511 => [8021,6451,:TM137,1,false].freeze,
    221128 => [8026,6440,:GREATBALL,1,false].freeze,
    221052 => [8018,6430,:FRESHWATER,3,false].freeze,
    220158 => [8018,6431,:FULLHEAL,1,false].freeze,
    246723 => [8022,6420,:TM138,1,false].freeze,
    247641 => [8038,6421,:XACCURACY,1,false].freeze,
    221427 => [8023,6410,:XACCURACY,1,false].freeze,
    219606 => [8018,6400,:FULLHEAL,1,false].freeze,
    218602 => [8013,6390,:PARALYZEHEAL,1,false].freeze,
    246781 => [8038,6380,:NESTBALL,1,false].freeze,
    220233 => [8022,6381,:ETHER,1,false].freeze,
    218935 => [8022,6382,:FIRESTONE,1,false].freeze,
    221132 => [8026,6370,:DIREHIT,1,false].freeze,
    221133 => [8026,6371,:ULTRABALL,1,false].freeze,
    221130 => [8026,6372,:GUARDSPEC,1,false].freeze,
    217743 => [8001,6360,:TM085,1,false].freeze,
    218008 => [8000,6361,:POTION,1,false].freeze,
    218236 => [8000,6363,:ANTIDOTE,1,false].freeze,
    217495 => [8028,6330,:ANTIDOTE,1,false].freeze,
    219438 => [8003,6332,:XATTACK,1,false].freeze,
    308401 => [8024,6320,:ENERGYROOT,1,false].freeze,
    316764 => [8025,6321,:REVIVE,1,false].freeze,
    316762 => [8025,6322,:XDEFENSE,1,false].freeze,
    316765 => [8025,6323,:TIMERBALL,1,false].freeze,
    218448 => [8004,6310,:POKEBALL,1,false].freeze,
    218449 => [8004,6311,:ENERGYROOT,1,false].freeze,
    220040 => [8006,6312,:FRESHWATER,3,false].freeze,
    221049 => [8018,6300,:FRESHWATER,1,false].freeze,
    219610 => [8018,6301,:FRESHWATER,1,false].freeze,
    217751 => [8012,6302,:ANTIDOTE,1,false].freeze,
    217750 => [8012,6303,:PARALYZEHEAL,1,false].freeze,
    220227 => [8005,6290,:QUICKBALL,1,false].freeze,
    220216 => [8005,6291,:MAXETHER,1,false].freeze,
    218824 => [8005,6292,:TM161,1,false].freeze,
    219654 => [8017,6293,:EXPCANDYL,1,false].freeze,
    220273 => [8009,6280,:XATTACK,1,false].freeze,
    220517 => [8039,6281,:TM056,1,false].freeze,
    250949 => [8039,6282,:NESTBALL,1,false].freeze,
    217991 => [8010,6270,:TM064,1,false].freeze,
    218487 => [8010,6271,:TM098,1,false].freeze,
    220341 => [8002,6272,:POTION,1,false].freeze,
    220340 => [8002,6273,:SUPERPOTION,1,false].freeze,
    219558 => [8007,6260,:RARECANDY,1,false].freeze,
    220122 => [8007,6261,:CHIPPEDPOT,1,false].freeze,
    219432 => [8007,6262,:TM083,1,false].freeze,
    218514 => [8004,6250,:SUPERPOTION,1,false].freeze,
    220410 => [8024,6251,:TM160,1,false].freeze,
    308411 => [8024,6252,:MAXETHER,1,false].freeze,
    221032 => [8024,6253,:TM164,1,false].freeze,
    219445 => [8003,6240,:GUARDSPEC,1,false].freeze,
    220480 => [8034,6241,:TM075,1,false].freeze,
    220147 => [8006,6230,:MUSCLEBAND,1,false].freeze,
    217835 => [8002,6220,:POKEBALL,1,false].freeze, # one fixed Mesagoza ramp pickup
    219447 => [8003,6211,:BIGROOT,1,false].freeze, # one fixed Cortondo tree pickup
    219449 => [8003,6210,:TM037,1,false].freeze, # Cortondo: one retail-world pickup, not crafting
    219892 => [8018,6201,:POTION,3,false].freeze,
    221031 => [8018,6202,:HYPERPOTION,2,false].freeze,
    218898 => [8018,6203,:POTION,3,false].freeze
  }.freeze
  APPROVED_QA_TILES = {220639=>[32,50].freeze,220640=>[36,51].freeze,220277=>[28,35].freeze,220146=>[36,24].freeze,219894=>[14,32].freeze,220189=>[32,27].freeze,217741=>[27,36].freeze,247636=>[25,45].freeze,220485=>[63,26].freeze,218734=>[39,9].freeze,218511=>[58,41].freeze,221128=>[33,20].freeze,221052=>[84,41].freeze,220158=>[89,41].freeze,246723=>[17,41].freeze,247641=>[45,15].freeze,221427=>[23,23].freeze,219606=>[45,54].freeze,218602=>[51,39].freeze,246781=>[34,17].freeze,220233=>[33,38].freeze,218935=>[34,40].freeze,221132=>[40,14].freeze,221133=>[37,18].freeze,221130=>[27,28].freeze,217743=>[16,8].freeze,218008=>[13,10].freeze,218236=>[13,17].freeze,217495=>[29,38].freeze,219438=>[48,20].freeze,308401=>[41,19].freeze,316764=>[40,8].freeze,316762=>[40,12].freeze,316765=>[43,18].freeze,218448=>[11,34].freeze,218449=>[9,41].freeze,220040=>[33,38].freeze,221049=>[64,39].freeze,219610=>[70,41].freeze,217751=>[28,32].freeze,217750=>[35,21].freeze,220227=>[34,58].freeze,220216=>[48,60].freeze,218824=>[68,12].freeze,219654=>[44,36].freeze,220273=>[17,34].freeze,220517=>[56,28].freeze,250949=>[13,24].freeze,217991=>[48,22].freeze,218487=>[18,24].freeze,220341=>[38,66].freeze,220340=>[42,66].freeze,219558=>[35,30].freeze,220122=>[49,42].freeze,219432=>[49,47].freeze,218514=>[44,37].freeze,220410=>[43,23].freeze,308411=>[49,26].freeze,221032=>[60,20].freeze,219445=>[5,35].freeze,220480=>[44,41].freeze,220147=>[31,35].freeze,217835=>[55,72].freeze,219449=>[40,20].freeze,219447=>[35,11].freeze}.freeze
  MACHINE_MOVES = {:TM074=>:REFLECT,:TM130=>:HELPINGHAND,:TM024=>:FIRESPIN,:TM004=>:AGILITY,:TM137=>:GRASSYTERRAIN,:TM138=>:PSYCHICTERRAIN,:TM085=>:REST,:TM161=>:TRICKROOM,:TM056=>:BULLETSEED,:TM064=>:BULKUP,:TM098=>:SKILLSWAP,:TM083=>:POISONJAB,:TM037=>:DRAININGKISS,:TM075=>:LIGHTSCREEN,:TM160=>:HURRICANE,:TM164=>:BRAVEBIRD}.freeze
  R33_SAFE_APPROACHES = {220639=>[31,50].freeze,220640=>[37,51].freeze,220277=>[29,35].freeze,220146=>[36,25].freeze,219894=>[15,32].freeze,220189=>[32,28].freeze,217741=>[27,37].freeze,247636=>[25,46].freeze,220485=>[64,26].freeze,218734=>[40,9].freeze,218511=>[58,42].freeze,221128=>[33,21].freeze,221052=>[84,42].freeze,220158=>[90,41].freeze,246723=>[17,42].freeze,247641=>[46,15].freeze,221427=>[24,23].freeze,219606=>[46,54].freeze,218602=>[51,40].freeze,246781=>[34,18].freeze,220233=>[33,39].freeze,218935=>[34,41].freeze}.freeze
  REJECTED = {219892 => [[64,46].freeze].freeze}.freeze
  DX = {2=>0,4=>-1,6=>1,8=>0}.freeze
  DY = {2=>1,4=>0,6=>0,8=>-1}.freeze

  def self.owned?
    BlueKalosAndroidBoot.owned? && Paldea02::PREFIX == PREFIX &&
      File.realpath(".") == ROOT
  rescue StandardError
    false
  end

  def self.label; "Paldea L6 Collectible"; end
  def self.event_name(pin); "#{label} #{pin} [QA]"; end

  def self.valid_compiled?(data,item,count)
    return false unless data && data.id == item && !data.is_key_item?
    exact_move = MACHINE_MOVES[item]
    return !data.is_machine? unless exact_move
    data.is_machine? && data.move == exact_move && count == 1
  end

  # The Medali pickup alone depends on the separately pinned rear path.
  def self.medali_rear_ready?
    defined?(PaldeaOpenMedali8009QA) &&
      PaldeaOpenMedali8009QA.instance_variable_get(:@enabled)==true &&
      defined?(PaldeaOpenMedaliRearPavement8009QA) &&
      PaldeaOpenMedaliRearPavement8009QA.instance_variable_get(:@enabled)==true
  end

  def self.medali_rear_floor?(raw)
    raw.is_a?(RPG::Map) && medali_rear_ready? &&
      [28,29,30,31].all? { |x| dry?(raw,x,35) }
  end

  def self.activate!(rows)
    return false unless owned? && rows.is_a?(Array) && rows.length.between?(1,65) && !@approved
    crypto = BlueMapIDKalosStartSeal.crypto
    PaldeaAndroidDisposableProfile.verify!(ITEMS_DATA,ITEMS_SHA,crypto,16_000_000)
    PaldeaAndroidDisposableProfile.verify!(ASSET,ASSET_SHA,crypto,1_000_000)
    seen = {}
    positions = {}
    verified = {}
    map_pins = {}
    rows.each do |row|
      unless row.is_a?(Array) && row.length == 9
        Paldea02.note("L6_ROW_REFUSED reason=shape")
        next
      end
      pin,x,y,sources,artifact,edition,method,qty,respawn = row
      known = REGISTRY[pin]
      unless known && [x,y].all? { |v| v.is_a?(Integer) && v >= 1 } &&
          APPROVED_QA_TILES[pin] == [x,y] &&
          sources.is_a?(Array) && sources.length == 2 && sources.uniq.length == 2 &&
          sources.all? { |v| v.is_a?(String) && v.strip.length >= 5 } &&
          artifact.is_a?(String) && artifact.match?(/\A[0-9a-f]{64}\z/) &&
          %w[Scarlet Violet].include?(edition) && method == "fixed_visible_ground" &&
          qty == known[3] && respawn == false && known[4] == false &&
          !REJECTED.fetch(pin,[]).include?([x,y])
        Paldea02.note("L6_ROW_REFUSED pin=#{pin} reason=evidence")
        next
      end
      map_id,eid,item,_verified_qty,_respawn = known
      if pin == 220277 && !medali_rear_ready?
        Paldea02.note("L6_ROW_REFUSED pin=220277 map=8009 reason=medali_rear_not_bound")
        next
      end
      if seen[pin] || positions[[map_id,x,y]] || (verified[map_id] && verified[map_id].key?(eid))
        Paldea02.note("L6_ROW_REFUSED pin=#{pin} map=#{map_id} reason=duplicate")
        next
      end
      data = GameData::Item.try_get(item)
      unless valid_compiled?(data,item,qty)
        reason = data && data.is_key_item? ? "key_item" : "compiled_item"
        Paldea02.note("L6_ROW_REFUSED pin=#{pin} map=#{map_id} item=#{item} reason=#{reason}")
        next
      end
      unless map_pins.key?(map_id)
        begin
          map_path,map_sha = SOURCE_MAPS.fetch(map_id)
          PaldeaAndroidDisposableProfile.verify!(map_path,map_sha,crypto,8_000_000)
          map_pins[map_id] = true
        rescue StandardError,ScriptError => e
          map_pins[map_id] = false
          Paldea02.fail_at("L6_MAP_PIN_REFUSED_#{map_id}",e)
        end
      end
      next unless map_pins[map_id]
      seen[pin] = true
      positions[[map_id,x,y]] = true
      (verified[map_id] ||= {})[eid] = [pin,item,qty,x,y,edition.dup.freeze].freeze
    end
    return false if verified.empty?
    @approved = verified.transform_values(&:freeze).freeze
    EventHandlers.add(:on_game_map_setup,:paldea_l6_ground_items_r16,
      proc { |mid,raw,tileset| PaldeaGroundItemsR16QA.install(mid,raw,nil,tileset) })
    Game.singleton_class.prepend(SavedMap) unless Game.singleton_class.ancestors.include?(SavedMap)
    Game_Event.prepend(FrontPickup) unless Game_Event.ancestors.include?(FrontPickup)
    Paldea02.note("L6_R16_READY approved=#{seen.length}")
    true
  rescue StandardError,ScriptError=>e
    @approved = nil
    Paldea02.fail_at("L6_R16_ACTIVATION_REFUSED",e)
    false
  end

  def self.edition?(name)
    $PokemonGlobal && defined?(PaldeaLegendsTrail) &&
      PaldeaLegendsTrail.edition($PokemonGlobal).to_s.casecmp?(name)
  end

  def self.current_row(mid,eid); @approved && @approved.fetch(mid,{})[eid]; end

  def self.story_ready_for_pickup?(mid)
    if mid==8020
      return defined?(PaldeaFreeWalkWestTwoThreeQA) &&
        PaldeaFreeWalkWestTwoThreeQA.instance_variable_get(:@bound)==true &&
        PaldeaFreeWalkWestTwoThreeQA.instance_variable_get(:@verified).is_a?(Hash) &&
        PaldeaFreeWalkWestTwoThreeQA.instance_variable_get(:@verified)[mid]==true
    end
    if mid==8021
      return defined?(PaldeaOpenEast8021QA) &&
        PaldeaOpenEast8021QA.instance_variable_get(:@enabled)==true
    end
    if mid==8013 || mid==8014
      return defined?(PaldeaOpenSouthernGroundQA) &&
        PaldeaOpenSouthernGroundQA.instance_variable_get(:@enabled)==true
    end
    if mid==8023
      return defined?(PaldeaOpenSurroundings8023QA) &&
        PaldeaOpenSurroundings8023QA.instance_variable_get(:@enabled)==true
    end
    if mid==8022
      return defined?(PaldeaOpenSurroundings8022QA) &&
        PaldeaOpenSurroundings8022QA.instance_variable_get(:@enabled)==true
    end
    if mid==8038
      return defined?(PaldeaFreeWalkNavi8038QA) &&
        PaldeaFreeWalkNavi8038QA.instance_variable_get(:@bound)==true &&
        PaldeaFreeWalkNavi8038QA.instance_variable_get(:@verified).is_a?(Hash) &&
        PaldeaFreeWalkNavi8038QA.instance_variable_get(:@verified)[mid]==true
    end
    if mid==8026
      return defined?(PaldeaFreeWalkRuchbah8026QA) &&
        PaldeaFreeWalkRuchbah8026QA.instance_variable_get(:@bound)==true &&
        PaldeaFreeWalkRuchbah8026QA.instance_variable_get(:@verified).is_a?(Hash) &&
        PaldeaFreeWalkRuchbah8026QA.instance_variable_get(:@verified)[mid]==true
    end
    if mid==8000 || mid==8001
      return defined?(PaldeaFreeWalkPostPrologueQA) && PaldeaFreeWalkPostPrologueQA.finished?(mid)
    end
    return true unless mid==8028
    $PokemonGlobal && defined?(PaldeaOpeningLighthouse) && defined?(PaldeaTreasureHunt) &&
      PaldeaOpeningLighthouse.viewed?($PokemonGlobal) && PaldeaTreasureHunt.briefed?($PokemonGlobal)
  rescue StandardError,ScriptError
    false
  end

  def self.pickup_sprite?(ev,mid,eid)
    row = current_row(mid,eid)
    row && owned? && story_ready_for_pickup?(mid) && edition?(row[5]) && ev.name == event_name(row[0]) &&
      [ev.x,ev.y] == row[3,2]
  end

  def self.dry?(map,x,y)
    x > 0 && y > 0 && x < map.width-1 && y < map.height-1 &&
      map.data[x,y,0] == 385 && map.data[x,y,1] == 0 && map.data[x,y,2] == 0
  end

  def self.protected?(map,pin,eid,x,y)
    map.events.key?(eid) || map.events.each_value.any? do |event|
      dist = (x-event.x).abs + (y-event.y).abs
      pages = event.pages
      transfer = pages.any? { |p| p.list.any? { |cmd| cmd.code == 201 } }
      native_item = pages.any? do |p|
        p.list.any? do |cmd|
          [111,355,655].include?(cmd.code) &&
            cmd.parameters.any? { |a| a.is_a?(String) && a.match?(/pbItemBall|pbReceiveItem/) }
        end
      end
      event.name == event_name(pin) || dist <= 1 || (transfer && dist <= 2) || (native_item && dist <= 3)
    end
  end

  def self.build(eid,row)
    pin,_item,_qty,x,y,_edition = row
    event = RPG::Event.new(x,y)
    event.id = eid
    event.name = event_name(pin)
    initial = RPG::Event::Page.new
    initial.trigger = 0
    initial.through = true
    initial.walk_anime = false
    initial.direction_fix = true
    initial.graphic.character_name = GRAPHIC
    initial.list = [RPG::EventCommand.new(355,0,
      ["PaldeaGroundItemsR16QA.pickup(@event_id,get_character(0))"]),
      RPG::EventCommand.new(0,0,[])]
    gone = RPG::Event::Page.new
    gone.trigger = 0
    gone.through = true
    gone.condition.self_switch_valid = true
    gone.condition.self_switch_ch = "A"
    gone.list = [RPG::EventCommand.new(0,0,[])]
    event.pages = [initial,gone]
    event
  end

  def self.remove_pre_prologue_cached_items(mid,raw,live)
    @approved[mid].each do |event_id,row|
      name = event_name(row[0])
      xy = row[3,2]
      raw_event = raw.events[event_id]
      if raw_event.is_a?(RPG::Event) && raw_event.name == name && [raw_event.x,raw_event.y] == xy
        raw.events.delete(event_id)
      end
      live_event = live && live.events[event_id]
      if live_event.is_a?(Game_Event) && live_event.name == name && [live_event.x,live_event.y] == xy
        live.events.delete(event_id)
        live.need_refresh = true
      end
    end
  end

  def self.install(mid,raw,live,tileset)
    return false unless @approved && @approved.key?(mid) && owned? && (([8000,8001,8002,8003,8004,8006,8034].include?(mid) && BluePocoPaldeaNative.active?(mid)) ||
       ([8003,8004,8005,8006,8007,8009,8010,8012,8013,8014,8017,8018,8020,8021,8022,8023,8024,8025,8026,8028,8038,8039].include?(mid) && PaldeaIntegrated.approved?(mid))) &&
      raw.is_a?(RPG::Map) && raw.events.is_a?(Hash) && tileset
    unless story_ready_for_pickup?(mid)
      remove_pre_prologue_cached_items(mid,raw,live) if mid==8000 || mid==8001
      return false
    end
    # Do not trust a changed geometry/role or install into an exterior walkability edit
    # that accidentally made the selected source an invalid tile.
    return false unless (tileset.passages[385] & 15)==0 && tileset.terrain_tags[385]==0
    @approved[mid].each do |event_id,row|
      pin,_item,_qty,x,y,edition = row
      next unless edition?(edition)
      if pin == 220277 && !medali_rear_floor?(raw)
        Paldea02.note("L6_R67_MEDALI_REAR_FLOOR_REFUSED pin=220277 map=8009 event=6500")
        next
      end
      if raw.events.key?(event_id) || (live && live.events.key?(event_id))
        e = live ? live.events[event_id] : raw.events[event_id]
        receipt(mid,event_id,row) if e && e.name == event_name(pin) && [e.x,e.y] == [x,y]
        Paldea02.note("L6_R16_KEEP_EXISTING pin=#{pin} map=#{mid} event=#{event_id}")
        next
      end
      approach = R33_SAFE_APPROACHES[pin]
      if approach && (!dry?(raw,approach[0],approach[1]) ||
         raw.events.values.any? { |e| [e.x,e.y] == approach })
        Paldea02.note("L6_R33_APPROACH_REFUSED pin=#{pin} map=#{mid} event=#{event_id}")
        next
      end
      if !dry?(raw,x,y) || protected?(raw,pin,event_id,x,y) ||
         !DX.any? { |dir,delta| dry?(raw,x+delta,y+DY[dir]) &&
           raw.events.values.none? { |e| [e.x,e.y] == [x+delta,y+DY[dir]] } }
        Paldea02.note("L6_R16_GEOMETRY_REFUSED pin=#{pin} map=#{mid} event=#{event_id}")
        next
      end
      candidate = build(event_id,row)
      instance = live ? Game_Event.new(mid,candidate,live) : nil
      raw.events[event_id] = candidate
      if instance
        live.events[event_id] = instance
        live.need_refresh = true
      end
      Paldea02.note("L6_R16_BOUND pin=#{pin} map=#{mid} event=#{event_id} xy=#{x},#{y}")
      receipt(mid,event_id,row)
    end
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("L6_R16_MAP_BIND_REFUSED",e)
    false
  end

  # Diagnostics read only in-memory state of the running, signed clone.
  # No filesystem save path, and no receipts may mutate inventory.
  def self.receipt(mid,eid,row)
    return unless owned? && $bag && $game_self_switches
    pin,item,_qty,_x,_y,_edition = row
    flag = !!$game_self_switches[[mid,eid,"A"]]
    Paldea02.note("L6_R16_STATE pin=#{pin} map=#{mid} event=#{eid} item=#{item} count=#{$bag.quantity(item)} collected=#{flag}")
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("L6_R16_RECEIPT_UNAVAILABLE",e)
  end

  module SavedMap
    def load_map(*args,**kw,&block)
      super.tap do
        live = $game_map
        if live.is_a?(Game_Map) && live.events.is_a?(Hash)
          raw = live.instance_variable_get(:@map)
          PaldeaGroundItemsR16QA.install(live.map_id,raw,live,live)
        end
      end
    end
  end

  module FrontPickup
    def over_trigger?
      if @trigger == 0 && @through && @character_name == PaldeaGroundItemsR16QA::GRAPHIC &&
         PaldeaGroundItemsR16QA.pickup_sprite?(self,@map_id,@id)
        return false
      end
      super
    end
  end

  def self.pickup(event_id,event)
    world = $game_map
    player = $game_player
    temp = $game_temp
    bag = $bag
    switches = $game_self_switches
    row = world && current_row(world.map_id,event_id)
    return false unless row && event && player && temp && bag && switches && owned? &&
      world.events[event_id].equal?(event) && pickup_sprite?(event,world.map_id,event_id)
    pin,item,count,x,y,_edition = row
    return false if pin == 220277 && !medali_rear_floor?(world.instance_variable_get(:@map))
    return false unless event.trigger == 0 && !temp.in_battle && !temp.player_transferring &&
      !Thread.current[RUNTIME_KEY] && (player.x-x).abs + (player.y-y).abs == 1 &&
      player.x + DX.fetch(player.direction,0) == x &&
      player.y + DY.fetch(player.direction,0) == y &&
      world.data[player.x,player.y,0] == 385
    flag = [world.map_id,event_id,"A"]
    return false if switches[flag]
    data = GameData::Item.try_get(item)
    return false unless valid_compiled?(data,item,count)
    Thread.current[RUNTIME_KEY] = true
    begin
      unless bag.can_add?(item,count)
        begin
          pbMessage("A mochila esta cheia. O item ficou no chao.".dup)
        rescue StandardError,ScriptError => e
          begin
            Paldea02.note("L6_R16_NOTICE_FAILED pin=#{pin} bag_full error=#{e.class}: #{e.message.to_s[0,120]}")
          rescue StandardError,ScriptError
          end
        end
        Paldea02.note("L6_R16_BAG_FULL pin=#{pin} item=#{item} qty=#{count}")
        return false
      end
      pocket = bag.pockets[data.pocket]
      snapshot = pocket.map { |entry| entry && entry.dup }
      before = bag.quantity(item)
      committed = false
      begin
        accepted = bag.add_all(item,count)
        if accepted && bag.quantity(item) == before+count && $game_map.equal?(world) &&
           $bag.equal?(bag) && $game_self_switches.equal?(switches) && !switches[flag]
          switches[flag] = true
          committed = true
        end
      ensure
        unless committed
          pocket.replace(snapshot)
          switches[flag] = false if $game_self_switches.equal?(switches) && switches[flag]
        end
      end
      return false unless committed
      world.need_refresh = true
      Paldea02.note("L6_R16_PICKUP pin=#{pin} item=#{item} before=#{before} after=#{bag.quantity(item)}")
      # Presentation is intentionally best-effort AFTER the permanent commit.
      # This can never clear the self switch or call any item-awarding helper.
      begin
        label = {:REVIVE=>"Revive",:XDEFENSE=>"X Defense",:HEALBALL=>"Heal Ball",:TIMERBALL=>"Timer Ball",:ENERGYROOT=>"Energy Root", :POTION=>"Potion",:FRESHWATER=>"Fresh Water leste",:ANTIDOTE=>"Antidote",:PARALYZEHEAL=>"Paralyze Heal",:DIREHIT=>"Dire Hit",:ULTRABALL=>"Ultra Ball",:TM085=>"TM085 Rest",:TM161=>"TM161 Trick Room",:XATTACK=>"X Attack",:TM056=>"TM056 Bullet Seed",:NESTBALL=>"Nest Ball",:ETHER=>"Ether",:FIRESTONE=>"Fire Stone",:TM064=>"TM064 Bulk Up",:TM098=>"TM098 Skill Swap",:RARECANDY=>"Rare Candy",:CHIPPEDPOT=>"Chipped Pot",:TM083=>"TM083 Poison Jab", :TM037=>"TM037 Draining Kiss", :BIGROOT=>"Big Root",
                   :POKEBALL=>"Poke Ball", :MUSCLEBAND=>"Muscle Band",
                  :GUARDSPEC=>"Guard Spec.", :TM075=>"TM075 Light Screen", :SUPERPOTION=>"Super Potion",
                  :TM160=>"TM160 Hurricane", :MAXETHER=>"Max Ether", :TM164=>"TM164 Brave Bird" }.fetch(item,item.to_s)
        pbMessage("Voce encontrou #{count} x #{label}!".dup)
      rescue StandardError,ScriptError => e
        begin
          Paldea02.note("L6_R16_NOTICE_FAILED pin=#{pin} error=#{e.class}: #{e.message.to_s[0,160]}")
        rescue StandardError,ScriptError
          # A presentation diagnostic must not surface as an EventScriptError.
        end
      end
      true
    ensure
      Thread.current[RUNTIME_KEY] = nil
    end
  end
end

