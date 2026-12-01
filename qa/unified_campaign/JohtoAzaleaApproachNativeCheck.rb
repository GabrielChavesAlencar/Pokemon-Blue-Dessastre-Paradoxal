# Native regional-only probe: lower Route 33 border and Azalea well apron.
module JohtoAzaleaApproachNativeCheck
  O=JohtoOpeningNativeCheck
  def self.run(config,result)
    input=File.binread(config,400).split("\n",-1)
    O.require!(input.length==4 && input[0]=="JOHTO_AZALEA_APPROACH_CONFIG_V1" &&
               input[1].match?(/\A[a-f0-9]{24}\z/) && input[3]=="",
               "Johto Azalea QA: wire inválido")
    r,a=O.integers(input[2],2)
    spawn,edge_r,edge_a,well=[[r,12,31],[r,0,35],[a,57,27],[a,49,20]]
    O.require!(r!=a && [r,a].all? { |id| (800...1000).cover?(id) } &&
               [$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==spawn,
               "Johto Azalea QA: escolha não efêmera")
    O.start_new
    initial=O.position
    O.require!(initial==spawn && !$DEBUG && !$game_switches[96] && $player.party.empty? &&
               ($player.autosave_steps || 0)==0 && Dir.empty?(SaveData::SAVE_DIR) &&
               $game_map.events.empty?,
               "Johto Azalea QA: estado inicial, mapa ou save não está isolado")
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    O.begin_autosave_audit(0)
    steps=[O.dry_walk(edge_r)]
    west=O.cross_pbs(scene,edge_r,edge_a,4)
    steps << O.dry_walk(well)
    arrived=O.position
    tile=$game_map.data[well[1],well[2],2]
    O.require!(arrived==well && $game_map.events.empty? && tile==2625 &&
               !$game_temp.player_transferring && !pbMapInterpreter.running?,
               "Johto Azalea QA: a escada exterior não corresponde ou possui transferência")
    steps << O.dry_walk(edge_a)
    east=O.cross_pbs(scene,edge_a,edge_r,6)
    steps << O.dry_walk(spawn)
    audit=O.autosave_audit
    O.require!(steps==[16,15,15,16] && initial==O.position &&
               [audit[:steps],audit[:walk],audit[:bumps],audit[:landings],audit[:thresholds]]==[64,64,[],[],[]] &&
               $player.autosave_steps==64 && $game_system.save_count==audit[:save_count] &&
               Dir.empty?(SaveData::SAVE_DIR),"Johto Azalea QA: rota, callback ou saves divergiram")
    rows=[initial,west,arrived,east,O.position,steps,[audit[:steps]]]
    File.binwrite(result,(["JOHTO_AZALEA_APPROACH_RESULT_V1",input[1]]+
                          rows.map { |x| x.join(",") }).join("\n")+"\n")
  ensure
    O.instance_variable_set(:@autosave_audit,nil)
    scene.dispose if scene
  end
end
