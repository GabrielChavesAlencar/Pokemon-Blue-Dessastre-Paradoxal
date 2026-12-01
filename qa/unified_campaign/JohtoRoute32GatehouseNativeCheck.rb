# Independent hosted R32 gatehouse geometry trial. No story, party, or saves.
module JohtoRoute32GatehouseNativeCheck
  O = JohtoOpeningNativeCheck

  def self.door(map,event,threshold,arrival)
    {"source"=>map,"destination"=>map,"event"=>event,
     "threshold"=>threshold,"arrival"=>arrival}
  end

  def self.run(config_file, result_file)
    cfg = File.binread(config_file,400).split("\n",-1)
    O.require!(cfg.length==4 && cfg[0]=="JOHTO_R32_GATEHOUSE_CONFIG_V1" &&
               cfg[1].match?(/\A[a-f0-9]{24}\z/) && cfg[3]=="",
               "Johto R32 QA: configuração inválida")
    mid, west_id, east_id=O.integers(cfg[2],3)
    spawn, goal = [mid,7,3], [mid,24,23]
    O.require!((800...1000).cover?(mid) && west_id>1 && east_id==west_id+1 &&
               [$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==spawn,
               "Johto R32 QA: início fora da geometria efêmera")
    O.start_new
    initial=O.position
    O.require!(initial==spawn && !$DEBUG && !$game_switches[96] &&
               ($player.autosave_steps || 0)==0 && $player.party.empty? &&
               Dir.empty?(SaveData::SAVE_DIR),"Johto R32 QA: personagem inicial não isolado")
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    O.begin_autosave_audit(0)
    outbound=O.cross(scene,door(mid,west_id,[13,3],[20,3]),dry:true)
    east_facing=$game_player.direction
    to_goal=O.dry_walk(goal)
    reached=O.position
    inbound=O.cross(scene,door(mid,east_id,[18,3],[12,3]),dry:true)
    west_facing=$game_player.direction
    from_exit=O.dry_walk(spawn)
    legs=[outbound.fetch("steps"),to_goal,inbound.fetch("steps"),from_exit]
    a=O.autosave_audit
    O.require!(east_facing==6 && west_facing==4 && legs==[6,40,42,5] &&
               [a[:steps],a[:walk],a[:bumps],a[:landings],a[:thresholds]]==[93,93,[],[],[]] &&
               $player.autosave_steps==93 && Dir.empty?(SaveData::SAVE_DIR) &&
               $game_system.save_count==a[:save_count],
               "Johto R32 QA: caminho, direção, autosave ou volta divergentes")
    rows=[initial,[*outbound.fetch("arrived"),east_facing,legs[0]],[*reached,to_goal],
          [*inbound.fetch("arrived"),west_facing,legs[2]],[*O.position,from_exit,a[:steps]]]
    File.binwrite(result_file, (["JOHTO_R32_GATEHOUSE_RESULT_V1",cfg[1]]+
                               rows.map { |r| r.join(",") }).join("\n")+"\n")
  ensure
    O.instance_variable_set(:@autosave_audit,nil)
    scene.dispose if scene
  end
end
