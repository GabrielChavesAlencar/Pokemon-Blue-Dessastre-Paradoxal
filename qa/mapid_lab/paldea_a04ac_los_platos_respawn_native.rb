# A04ac · Disposable proof of Essentials checkpoint/blackout mechanics.
# It does not add PALDEA to the production BlueRegionalRespawn policy.
module PaldeaA04acLosPlatosRespawn
  ROAD=PaldeaA04oNativeRoad
  NURSE=PaldeaLosPlatosCenterNative
  WALK=PaldeaA04ReciprocalNative
  FRONT=[8001,27,11,8].freeze
  AREA=[8012,36,27].freeze
  MARKER="MAPID_PALDEA_A04AC_LOS_PLATOS_STOCK_RESPAWN_OK"
  ACCEPT_MARKER="MAPID_PALDEA_A04R_NEMONA_RETURN_FREE_NURSE_OK"
  STOCK={pbSetPokemonCenter: [627,[]].freeze,
         pbStartOver: [80,[[:opt,:gameover]]].freeze}.freeze

  def self.need(ok,why)
    raise "A04ac Los Platos stock respawn: #{why}" unless ok
  end

  # The fixture deliberately exercises the unchanged stock primitives, not
  # a fake PALDEA branch of the existing production region wrapper.
  def self.stock(name)
    method_object=method(name)
    if defined?(BlueRegionalRespawn::NativeCheckpoints) &&
       method_object.owner==BlueRegionalRespawn::NativeCheckpoints
      method_object=method_object.super_method
    end
    line,args=STOCK.fetch(name)
    loc=method_object && method_object.source_location
    need(method_object && method_object.owner==Object &&
         loc && loc[1]==line && method_object.parameters==args,
         "unrecognized native #{name} method")
    method_object
  end

  def self.protected_fields
    [$player.money,Marshal.dump($bag),Marshal.dump($PokemonGlobal.blue_regions),
     $player.badge_count,$player.party.map { |p| [p.object_id,p.species,p.level,p.exp,p.item_id,p.moves.map(&:id)] }]
  end

  def self.prove(profile,nonce,road,party_ids)
    profile=File.realpath(profile)
    saves=File.realpath(File.join(profile,"saves"))
    need(ENV.fetch("BLUE_PALDEA_A04AC_RESPAWN","0")=="1" &&
         ENV.fetch("BLUE_PALDEA_A04R_WITH_NURSE","0")=="1" &&
         ENV.fetch("BLUE_PALDEA_A04O_WALK","0")=="1" &&
         File.basename(profile).casecmp?("blue-paldea-nemona-fight-profile") &&
         nonce.match?(/\A[0-9a-f]{24}\z/) && File.dirname(saves).casecmp?(profile) &&
         File.realpath(SaveData::SAVE_DIR).casecmp?(saves) && Dir.empty?(saves),
         "not the exact no-save hosted fixture")
    receipt=File.binread(File.join(profile,"battle-nurse-ok.txt")).split(",")
    need(receipt==[nonce,ACCEPT_MARKER,"2","1","1"] &&
         NURSE.answers==[false,true] && WALK.position==FRONT.take(3) && $game_player.direction==8 &&
         $game_map.events.keys.sort==[1,2,3,201] &&
         !pbMapInterpreter.running? && !$game_temp.player_transferring &&
         $player.party.map(&:object_id)==party_ids &&
         $player.party.map(&:species)==[:FUECOCO],
         "no exact preceding native nurse refusal and acceptance")
    need(!$DEBUG && !$game_player.through && !pbInBugContest? &&
         $scene.is_a?(Scene_Map) && $stats.blacked_out_count.is_a?(Integer),
         "blocked or non-stock field scene")

    # QA invokes registration only at the accepted nurse pose. The authored
    # A04r nurse itself remains unchanged and still does not register respawn.
    native_set=stock(:pbSetPokemonCenter)
    native_blackout=stock(:pbStartOver)
    snapshot=protected_fields
    native_set.call
    need(NURSE.respawn==FRONT && protected_fields==snapshot,
         "native registration did not keep the exact dry north-facing point")
    count=ROAD.trail(profile,"A04ac from accepted nurse to north-bound road",road[0])
    count+=ROAD.cross(road[1],profile)
    need(count==17 && WALK.position==AREA && $game_player.direction==8 &&
         NURSE.respawn==FRONT && protected_fields==snapshot,
         "real Player Touch did not reach the authenticated Area One point")
    # Seed only depletion in scratch; this is not a spawned opponent or an
    # assertion that the preceding authentic Nemona fight caused blackout.
    mon=$player.party.fetch(0)
    mon.moves.fetch(0).pp=0
    mon.hp=0
    need($player.able_pokemon_count==0,"scratch party did not faint")
    previous=$stats.blacked_out_count
    native_blackout.call
    need($stats.blacked_out_count==previous+1 && WALK.position==FRONT.take(3) &&
         $game_player.direction==FRONT[3] && NURSE.respawn==FRONT &&
         !$game_temp.player_transferring && !pbMapInterpreter.running? &&
         !$game_map.events.values.any?(&:starting) && $player.able_pokemon_count==1 &&
         mon.hp==mon.totalhp && mon.status==:NONE && mon.moves.all? { |m| m.pp==m.total_pp } &&
         $game_switches[Settings::STARTING_OVER_SWITCH] && protected_fields==snapshot,
         "native blackout did not heal and land safely in Los Platos")
    safe=WALK.walk(profile,"A04ac walk off the restore point and back without autohealing",
                   [[2,27,12,true],[8,27,11,true]])
    need(safe==[2,0] && NURSE.respawn==FRONT && protected_fields==snapshot &&
         $stats.blacked_out_count==previous+1 && Dir.empty?(saves),
         "restored pose retriggered or left a save")
    File.binwrite(File.join(profile,"los-platos-respawn-ok.txt"),
      [nonce,MARKER,"8001,27,11,8","8012,36,27","17","2","one_stock_blackout",
       "seeded_faint_no_battle","no_save","no_regional_policy"].join("\n")+"\n")
  end
end
