# Authored PBS topology only. No maps or cave events authored, no saves.
module JohtoRoute32CoastCheck
  O = JohtoOpeningNativeCheck

  def self.run(config_file, result_file)
    cfg=File.binread(config_file,400).split("\n",-1)
    O.require!(cfg.length==4 && cfg[0]=="JOHTO_R32_COAST_CONFIG_V1" &&
               cfg[1].match?(/\A[a-f0-9]{24}\z/) && cfg[3]=="",
               "Johto Coast QA: configuração inválida")
    r32,whiteport,r33=O.integers(cfg[2],3)
    spawn,south,white_n,white_w,r33_e,mouth=[[r32,24,23],[r32,23,74],[whiteport,23,0],
                                             [whiteport,0,18],[r33,59,18],[r33,49,16]]
    O.require!([r32,whiteport,r33].uniq.length==3 &&
               [r32,whiteport,r33].all? { |id| (800...1000).cover?(id) } &&
               [$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==spawn,
               "Johto Coast QA: início fora da cópia efêmera")
    O.start_new
    initial=O.position
    O.require!(initial==spawn && !$DEBUG && !$game_switches[96] && $player.party.empty? &&
               ($player.autosave_steps || 0)==0 && Dir.empty?(SaveData::SAVE_DIR),
               "Johto Coast QA: estado inicial não isolado")
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    O.begin_autosave_audit(0)
    walks = [O.dry_walk(south)]
    outbound1=O.cross_pbs(scene,south,white_n,2)
    walks << O.dry_walk(white_w)
    outbound2=O.cross_pbs(scene,white_w,r33_e,4)
    walks << O.dry_walk(mouth)
    exterior=O.position
    O.require!($game_map.events.values.none? { |ev| [ev.x,ev.y]==mouth[1,2] } &&
               !$game_temp.player_transferring && !pbMapInterpreter.running?,
               "Johto Coast QA: boca exterior não deve possuir evento de entrada")
    walks << O.dry_walk(r33_e)
    back2=O.cross_pbs(scene,r33_e,white_w,6)
    walks << O.dry_walk(white_n)
    back1=O.cross_pbs(scene,white_n,south,8)
    walks << O.dry_walk(spawn)
    audit=O.autosave_audit
    O.require!(initial==O.position && walks==[68,41,12,12,41,68] &&
               [audit[:steps],audit[:walk],audit[:bumps],audit[:landings],audit[:thresholds]]==[246,246,[],[],[]] &&
               $player.autosave_steps==246 && Dir.empty?(SaveData::SAVE_DIR) &&
               $game_system.save_count==audit[:save_count],
               "Johto Coast QA: percurso ou estado sintético divergiu")
    rows=[initial,outbound1,outbound2,exterior,back2,back1,O.position,walks,[audit[:steps]]]
    File.binwrite(result_file,(["JOHTO_R32_COAST_RESULT_V1",cfg[1]]+
                               rows.map { |r| r.join(",") }).join("\n")+"\n")
  ensure
    O.instance_variable_set(:@autosave_audit,nil)
    scene.dispose if scene
  end
end
