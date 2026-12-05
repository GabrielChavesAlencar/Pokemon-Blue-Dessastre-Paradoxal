# Draft: run only in the dedicated GitHub-hosted Windows scratch directory.
module BlueGalarBedeFieldProbe
  MARKER="MAPID_GALAR_B03_BEDE_FIELD_NATIVE_OK".freeze
  NAME="Bede".freeze
  GRAPHIC="trainer_PSYCHIC_M".freeze
  MAP_ID=7026
  BODY=[37,6].freeze
  STAND=[37,7].freeze
  CAPS=[[37,40,2],[37,1,8],[10,40,2]].freeze

  module RefuseSave
    def save_to_file(*)
      raise "unexpected write in Galar Bede visual-only fixture"
    end
  end

  def self.need(ok,message)
    raise message unless ok
  end

  def self.pos
    [$game_map.map_id,$game_player.x,$game_player.y]
  end

  def self.idle?
    !$DEBUG && !$game_player.through && !pbMapInterpreter.running? &&
      !$game_temp.player_transferring && !$game_temp.message_window_showing
  end

  def self.block(ix,iy,dir,tag)
    $game_player.moveto(ix,iy)
    before=pos
    need(before==[MAP_ID,ix,iy] && idle? && !$game_player.passable?(ix,iy,dir),
         "#{tag}: native collision no longer blocks #{before.inspect} direction #{dir}")
    $game_player.move_generic(dir,true)
    Graphics.update
    $scene.updateMaps
    $scene.updateSpritesets
    need(pos==before && idle? && !$game_player.moving?,"#{tag}: blocker caused movement or logic")
  end

  def self.run
    profile=File.realpath(ENV.fetch("BLUE_GALAR_BEDE_PROFILE"))
    saves=File.realpath(File.join(profile,"saves"))
    token=ENV.fetch("BLUE_GALAR_BEDE_NONCE")
    phase=ENV.fetch("BLUE_GALAR_BEDE_PHASE")
    need(File.basename(profile).casecmp?("blue-mapid-galar-bede-profile") &&
         File.dirname(saves).casecmp?(profile) && Dir.empty?(saves) &&
         token.match?(/\A[0-9a-f]{24}\z/),"wrong empty isolated fixture")
    if phase=="compile"
      need(!File.exist?("Data/Map7026.rxdata"),"mine mounted before compiling clean Kanto")
      File.binwrite(File.join(profile,"compiled.txt"),[token,"kanto_precompiled_without_bede"].join(","))
      return
    end
    need(phase=="actor","unknown Bede fixture phase")
    $DEBUG=false
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    SaveData.singleton_class.prepend(RefuseSave)
    SaveData.initialize_bootup_values
    Game.start_new
    $game_system.encounter_disabled=true
    before_count=$game_system.save_count
    before_logic=Marshal.dump([$game_switches,$game_variables,$game_self_switches,$player.party])
    $map_factory.setup(MAP_ID)
    $game_player.moveto(*STAND)
    $scene=Scene_Map.new
    begin
      $scene.send(:createSpritesets)
      Graphics.transition(0)
      need(pos==[MAP_ID,*STAND] && idle? && $game_map.events.keys==[1],"wrong native placement")
      b=$game_map.events.fetch(1)
      ev=b.instance_variable_get(:@event)
      need(ev.id==1 && ev.name==NAME && [b.x,b.y]==BODY &&
           b.direction==2 && b.character_name==GRAPHIC && !b.through &&
           b.list.map { |op| op.code }==[0],
           "native Bede record, pose or command differs")
      set=$scene.instance_variable_get(:@spritesets).fetch(MAP_ID)
      drawn=set.instance_variable_get(:@character_sprites)
      draw=drawn.find { |s| s.character.equal?(b) }
      need(drawn.length==1 && draw && draw.visible && draw.bitmap &&
           !draw.bitmap.disposed? && [draw.src_rect.width,draw.src_rect.height]==[32,48],
           "native scene did not bind the verified walking graphic to Bede")
      block(*STAND,8,"Bede")
      $game_player.turn_generic(8)
      $game_player.check_event_trigger_there([0])
      need(!b.starting && idle? && pos==[MAP_ID,*STAND],"an action started a visual-only event")
      CAPS.each { |x,y,d| block(x,y,d,"sealed mine cap") }
      need(Marshal.dump([$game_switches,$game_variables,$game_self_switches,$player.party])==before_logic &&
           $game_system.save_count==before_count && Dir.empty?(saves),"probe changed player, story values or saves")
    ensure
      $scene.send(:disposeSpritesets) if $scene && $scene.respond_to?(:disposeSpritesets,true)
    end
    File.binwrite(File.join(profile,"visual.txt"),[token,MARKER,MAP_ID,1,GRAPHIC,32,48,1,3,0,0].join(","))
  end
end
