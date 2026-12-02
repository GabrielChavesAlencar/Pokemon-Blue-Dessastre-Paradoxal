# Original Olivine promenade, visibly stop at sea and solid harbor building.
module JohtoOlivineHarborWalkCheck
  O=JohtoOpeningNativeCheck
  PHASE="Data/blue-johto-azalea-phase.txt".freeze
  LF=10.chr.freeze

  def self.need(ok,msg); O.require!(ok,"Calçadão Olivine QA: #{msg}"); end
  def self.phase(s); File.binwrite(PHASE,s); end

  def self.stock_world?
    !defined?(BlueRegions) && !defined?(BlueJohtoOlivineCianwood) && $PokemonGlobal &&
      !$PokemonGlobal.respond_to?(:blue_regions,true) && !$PokemonGlobal.respond_to?(:blue_regions=,true) &&
      !$PokemonGlobal.instance_variable_defined?(:@blue_regions)
  end

  def self.decode(raw)
    lines=raw.split(LF,-1)
    need(lines.size==4 && lines[0]=="JOHTO_OLIVINE_HARBOR_CONFIG_V1" && lines[3]=="" &&
      lines[1].bytesize==24 && lines[1].delete("0123456789abcdef").empty?,"Wire inválido")
    id=O.integers(lines[2],1).first
    need((800...1000).cover?(id),"ID fora de QA")
    [lines[1],id]
  end

  def self.deny_at(scene,at,direction,blocked,water)
    x,y=at[1,2]
    dx,dy=O::DIRS.fetch(direction)
    tag=$game_map.terrain_tag(*blocked)
    need(O.position==at && blocked==[x+dx,y+dy] && $game_map.valid?(*blocked) &&
      (water ? tag.can_surf_freely : O.dry_tile?(blocked)) &&
      !$game_player.passable?(x,y,direction) && !$game_temp.player_transferring && !pbMapInterpreter.running?,
      "O destino deixou de ser o bloqueio original #{blocked.inspect}")
    O.measure_foot_action(:bump,at) do
      $game_player.move_generic(direction,true)
      need(O.position==at && $game_player.moving? && $game_player.instance_variable_get(:@bumping)==true,
        "Não houve colisão física nativa em #{blocked.inspect}")
      O.finish_foot_animation
    end
    scene.updateMaps
    scene.updateSpritesets
    Graphics.update
    need(O.position==at && !$game_temp.player_transferring && !pbMapInterpreter.running?,
      "Colisão mexeu na posição ou abriu transferência")
    O.on_foot!
    [*at,direction,*blocked]
  end

  def self.run(config,result)
    token,city=decode(File.binread(config,221))
    home=[city,22,16]; quay=[city,24,40]; front=[city,22,41]
    phase("OLIVINE_HARBOR_NORTH_START")
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
      !defined?(BlueRegions) && !defined?(BlueJohtoOlivineCianwood) && !$DEBUG,
      "Início difere do marco norte original")
    O.start_new
    need(O.position==home && $game_map.name=="Olivine North Regional QA" && $game_map.events.empty? &&
      [$game_map.width,$game_map.height]==[72,70] && ($player.autosave_steps||0)==0 &&
      stock_world? && $player.party.empty? && Dir.empty?(SaveData::SAVE_DIR) &&
      !$game_switches[96] && !$game_switches[97],"Olivine não está isolada")
    factory=$map_factory; map=$game_map
    badges=$player.badges.dup; bag=Marshal.dump($bag); switches=Marshal.dump($game_switches)
    distance=$stats.distance_walked; bumps=$stats.bump_count; swims=$stats.surf_count
    scene=Scene_Map.new; $scene=scene; scene.createSpritesets; Graphics.transition(0)
    O.begin_autosave_audit(0)
    phase("OLIVINE_HARBOR_DRY_PROMENADE")
    legs=[O.dry_walk(quay)]
    need(legs==[48] && $map_factory.maps.compact.map(&:map_id)==[city],"Calçadão seco mudou")

    phase("OLIVINE_HARBOR_NATIVE_SEA_REFUSAL")
    sea=deny_at(scene,quay,6,[25,40],true)
    legs<<O.dry_walk(front)
    phase("OLIVINE_HARBOR_ORIGINAL_FACADE_STOP")
    roof=deny_at(scene,front,2,[22,42],false)

    phase("OLIVINE_HARBOR_NATIVE_DRY_RETURN")
    legs<<O.dry_walk(home)
    audit=O.autosave_audit
    counts=[audit[:steps],audit[:walk],audit[:bumps].size,audit[:thresholds].size,Dir.children(SaveData::SAVE_DIR).size]
    need(legs==[48,3,47] && counts==[100,98,2,0,0] && audit[:bumps]==[quay,front] &&
      audit[:landings].empty? && $player.autosave_steps==100 &&
      $stats.distance_walked-distance==98 && $stats.bump_count-bumps==2 && $stats.surf_count==swims &&
      $game_system.save_count==audit[:save_count] && O.position==home &&
      $game_map.equal?(map) && $map_factory.equal?(factory) && $map_factory.maps.compact.map(&:map_id)==[city] &&
      $game_map.events.empty? && !$game_temp.player_transferring && !pbMapInterpreter.running? &&
      stock_world? && $player.party.empty? && $player.badges==badges &&
      Marshal.dump($bag)==bag && Marshal.dump($game_switches)==switches,
      "Retorno/cadência divergiu: pernas=#{legs.inspect}, ticks=#{counts.inspect}")
    O.on_foot!
    data=[home,legs,sea,roof,O.position,counts,[$stats.surf_count-swims,$game_map.events.size,($game_temp.player_transferring ? 1 : 0)]]
    File.binwrite(result,(["JOHTO_OLIVINE_HARBOR_RESULT_V1",token]+data.map { |p| p.join(",") }).join(LF)+LF)
  ensure
    O.instance_variable_set(:@autosave_audit,nil)
    scene.dispose if scene
  end
end
