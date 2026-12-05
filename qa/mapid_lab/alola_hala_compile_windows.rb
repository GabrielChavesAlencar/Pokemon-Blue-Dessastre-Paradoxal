# AL01ai: runner-only Hala contact, never loaded by the installed game.
require_relative "alola_seam_iki_diagnose"
module AlolaHalaCompileNative
  MARKER="MAPID_ALOLA_AL01AI_HALA_DISPOSABLE_NPCTRAINER_OK"
  BASELINE="MAPID_ALOLA_AL01AI_HALA_KANTO_BASELINE_OK"
  ID=6000
  def self.need(ok, message)
    raise message unless ok
  end

  def self.position
    [$game_map.map_id, $game_player.x, $game_player.y]
  end

  def self.step(direction, expect, allowed = true)
    before = position
    need(before[0] == ID && !$game_player.through && !$game_temp.player_transferring,
         "native state drift before #{before.inspect}")
    need($game_player.passable?(before[1], before[2], direction) == allowed,
         "unexpected engine passage #{before.inspect}/#{direction}")
    $game_player.move_generic(direction, true)
    deadline = System.uptime + 4
    while $game_player.moving? || $game_player.jumping?
      Graphics.update
      Input.update
      $game_player.update
      need(System.uptime < deadline, "native motion timed out")
    end
    $scene.updateMaps
    $scene.updateSpritesets
    need(position == expect && $map_factory.equal?(@factory) && !$game_temp.player_transferring &&
         !pbMapInterpreter.running?, "native movement expected #{expect.inspect}, got #{position.inspect}")
    allowed ? @walk += 1 : @blocked += 1
  end

  def self.go_to(x, y)
    while position[1] != x
      direction = position[1] < x ? 6 : 4
      step(direction, [ID, position[1] + (direction == 6 ? 1 : -1), position[2]])
    end
    while position[2] != y
      direction = position[2] < y ? 2 : 8
      step(direction, [ID, position[1], position[2] + (direction == 2 ? 1 : -1)])
    end
  end

  EXPECTED_PARTY=[
    [:MACHOP,15,:GUTS,nil,0,[:KARATECHOP,:REVENGE,:FOCUSENERGY]],
    [:MAKUHITA,15,:THICKFAT,nil,0,[:ARMTHRUST,:SANDATTACK,:FAKEOUT]],
    [:CRABRAWLER,16,:IRONFIST,:FIGHTINIUMZ,0,[:PURSUIT,:POWERUPPUNCH,:LEER]]
  ].freeze

  def self.compile_disposable_trainer(profile, saves, actor)
    root=File.realpath(File.join(profile,"trainer-compile"))
    need(File.dirname(root).downcase==profile.downcase && Dir.empty?(File.join(root,"Data")),
         "expected a fresh nested compiler directory")
    path="PBS/trainers_alola_hala_disposable.txt"
    pbs=File.realpath(File.join(root,path))
    need(File.dirname(pbs).downcase==File.join(root,"PBS").tr("\\","/").downcase &&
         File.file?(pbs) && !File.symlink?(pbs) && actor.character_name=="NPC_FRLG_Gentleman" &&
         position==[ID,14,15] && $game_player.direction==6 &&
         !pbMapInterpreter.running? && !$game_temp.player_transferring, "wrong actor, location or PBS")
    old=GameData::Trainer::DATA.dup
    need(!old.empty? && !GameData::Trainer.exists?(:GENTLEMAN,"Hala QA Melemele",0),
         "unexpected pre-existing trainer record")
    party_before=$player.party.map(&:object_id)
    inventory=Marshal.dump($bag)
    flags=Marshal.dump([$game_switches,$game_variables])
    route=position
    begin
      Dir.chdir(root) do
        Compiler.send(:compile_trainers,path)
        need(File.file?("Data/trainers.dat") && File.size("Data/trainers.dat")>0 &&
             GameData::Trainer::DATA.length==1, "did not compile one actual trainer in isolated output")
        row=GameData::Trainer.get(:GENTLEMAN,"Hala QA Melemele",0)
        need(row.pokemon.length==3 && row.trainer_type==:GENTLEMAN && row.items==[:ZRING],
             "compiled record differs from source")
        foe=row.to_trainer
        need(foe.instance_of?(NPCTrainer) && foe.trainer_type==:GENTLEMAN && foe.name=="Hala QA Melemele" &&
             foe.items==[:ZRING] && foe.party.length==3,"not a native named NPCTrainer")
        seen=foe.party.map do |pkmn|
          need(pkmn.instance_of?(Pokemon),"not an actual Pokemon instance")
          [pkmn.species,pkmn.level,pkmn.ability&.id,pkmn.item&.id,pkmn.gender,pkmn.moves.map(&:id)]
        end
        need(seen==EXPECTED_PARTY,"actual party differs: #{seen.inspect}")
      end
    ensure
      GameData::Trainer::DATA.replace(old)
    end
    need(GameData::Trainer::DATA.keys==old.keys && old.all? { |k,v| GameData::Trainer::DATA[k].equal?(v) } &&
         !GameData::Trainer.exists?(:GENTLEMAN,"Hala QA Melemele",0) &&
         $player.party.map(&:object_id)==party_before && Marshal.dump($bag)==inventory &&
         Marshal.dump([$game_switches,$game_variables])==flags && position==route &&
         !pbMapInterpreter.running? && !$game_temp.player_transferring && Dir.empty?(saves),
         "trainer proof altered baseline runtime, adventure, bag, party or save")
    3
  end

  def self.run
    nonce=ENV.fetch("BLUE_ALOLA_HALA_COMPILE6000_NONCE")
    profile=File.realpath(ENV.fetch("BLUE_ALOLA_HALA_COMPILE6000_PROFILE"))
    saves=File.realpath(File.join(profile,"saves"))
    need(nonce.match?(/\A[0-9a-f]{24}\z/) && File.dirname(saves).downcase==profile.downcase &&
         Dir.empty?(saves),"not an empty disposable Windows profile")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    SaveData.initialize_bootup_values
    Game.start_new
    need($data_system.start_map_id==278 && $game_map.map_id==278 &&
         !GameData::Species.try_get(:BULBASAUR).nil?,"compiled Kanto baseline missing")
    $map_factory.setup(276)
    need(position[0]==276 && [$game_map.width,$game_map.height]==[50,20],"Pallet tileset owner missing")
    palette=load_data("Data/Map276.rxdata").tileset_id
    phase=ENV.fetch("BLUE_ALOLA_HALA_COMPILE6000_PHASE")
    if phase=="baseline"
      need(!File.exist?("Data/Map6000.rxdata") && Dir.empty?(saves),"Iki mounted during baseline")
      File.binwrite("Data/blue-alola-hala-compile6000-baseline.txt",[nonce,BASELINE,276,278].join(","))
      return
    end
    need(phase=="route" && File.exist?("Data/Map6000.rxdata") &&
         [6001,6010,6028,6029,6030,6031].none? { |i| File.exist?("Data/Map#{i}.rxdata") },
         "unexpected neighbor/interior substitution or missing route phase")
    native=load_data("Data/Map6000.rxdata")
    need(native.tileset_id==palette && native.events.keys==[1],"wrong authored map or palette")
    e=native.events[1]
    need(e.x==15 && e.y==15 && e.pages.length==1,"fixture actor or geometry moved")
    page=e.pages[0]
    need(page.trigger==0 && page.graphic.character_name=="NPC_FRLG_Gentleman" &&
         page.graphic.direction==4 && page.list.length==1 && page.list[0].code==0,
         "fixture fallback identity or action altered")
    $map_factory.setup(ID)
    $game_player.moveto(14,25) # first disposable placement only
    need(position==[ID,14,25] && [$game_map.width,$game_map.height]==[29,27] &&
         $game_map.events.keys==[1],"engine did not load exactly one fixture actor")
    actor=$game_map.events[1]
    need(actor.x==15 && actor.y==15 && actor.direction==4 &&
         actor.character_name=="NPC_FRLG_Gentleman" && !actor.through &&
         File.file?("Graphics/Characters/NPC_FRLG_Gentleman.png"),"stock walking actor not bound natively")
    @factory=$map_factory
    @walk=@blocked=0
    old_scene=$scene
    $scene=Scene_Map.new
    begin
      $scene.send(:createSpritesets)
      Graphics.transition(0)
      AlolaIkiSeamSaveBoundary.install!
      fence=AlolaIkiSeamSaveBoundary::Fence.new(saves)
      AlolaIkiSeamSaveBoundary.with(fence) do
        step(2,position,false) # sealed southern terrain edge
        go_to(14,15)
        step(6,position,false) # actor remains an actual obstacle (not through)
        need($game_player.direction==6 && !pbMapInterpreter.running? &&
             actor.direction==4,"contact did not reach a face-to-face inert state")
        @roster_count=compile_disposable_trainer(profile,saves,actor)
        go_to(14,13)
        go_to(14,15)
        go_to(14,25)
      end
      need(@walk==24 && @blocked==2 && @roster_count==3 && position==[ID,14,25] &&
           $game_map.events.keys==[1] && actor.equal?($game_map.events[1]) &&
           !pbMapInterpreter.running? && !$game_temp.player_transferring && Dir.empty?(saves),
           "native totals, caps, stock actor or save isolation changed")
      File.binwrite("Data/blue-alola-hala-compile6000-pass.txt",[nonce,MARKER,ID,@walk,@blocked,1,@roster_count,1,0].join(","))
      puts MARKER
    ensure
      $scene.send(:disposeSpritesets) if $scene.respond_to?(:disposeSpritesets,true)
      $scene=old_scene
    end
  end
end
