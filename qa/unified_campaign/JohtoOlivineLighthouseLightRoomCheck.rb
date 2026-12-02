# Physical 5F/top stairs and locked lift; no story or original-lighting claim.
load "Data/blue-johto-lighthouse-2f-v57-verified.rb"
module JohtoOlivineLighthouseLightRoomCheck
  Q=JohtoOlivineLighthouse2FCleanCheck
  O=Q::O
  LF=Q::LF
  def self.need(ok,msg); O.require!(ok,"Sala do Farol QA: #{msg}"); end

  def self.decode(raw)
    ls=raw.split(LF,-1)
    need(ls.size==4 && ls[0]=="JOHTO_OLIVINE_LIGHTHOUSE_LIGHT_ROOM_CONFIG_V1" && ls[3]=="" &&
         ls[1].bytesize==24 && ls[1].delete("0123456789abcdef").empty?,"Wire inválido")
    ids=O.integers(ls[2],7)
    need(ids.uniq.size==7 && ids.all? { |n| (800...1000).cover?(n) },"IDs fora de QA")
    [ls[1],ids]
  end

  def self.run(cfg,out)
    token,ids=decode(File.binread(cfg,221))
    v,z=ids.last(2)
    home=[v,4,6]
    lower="Olivine Lighthouse 5F Clean-Room QA"
    higher="Olivine Lighthouse Light Room Clean-Room QA"
    Q.phase("LIGHTHOUSE_LIGHT_ROOM_PRIOR_5F_START")
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
      !defined?(BlueRegions) && !defined?(BlueJohtoOlivineCianwood) && !$DEBUG,"Início fora de QA")
    O.start_new
    factory=$map_factory
    Q.room(v,lower,[17,17],[1,2],factory)
    lower_tiles=[[10,10],[10,9]]
    alt=lower_tiles.map { |p| $game_map.data[*p,2] }
    need(O.position==home && alt==[1092,2289] && $player.party.empty? && ($player.autosave_steps||0)==0 &&
      Dir.empty?(SaveData::SAVE_DIR) && !$game_switches[96] && !$game_switches[97],
      "Início não é 5F com uma única abertura")
    dist=$stats.distance_walked; bumps=$stats.bump_count; wet=$stats.distance_surfed; surf=$stats.surf_count
    bag=Marshal.dump($bag); switches=Marshal.dump($game_switches); badges=$player.badges.dup
    scene=Scene_Map.new; $scene=scene; scene.createSpritesets; Graphics.transition(0)
    O.begin_autosave_audit(0)
    n,alternate=Q.deny(scene,v,[9,9],6,[10,9],2289)
    legs=[n]

    Q.phase("LIGHTHOUSE_LIGHT_ROOM_NATIVE_ASCENT")
    up=Q.cross(scene,v,2,[10,10],z,[9,11],2)
    legs<<up["steps"]
    Q.room(z,higher,[17,17],[1],factory)
    Q.phase("LIGHTHOUSE_LIGHT_ROOM_EMPTY_DIM_STOCK_AND_SEALED_LIFT")
    top=[$game_map.data[8,4,2],$game_map.data[7,8,0],$game_map.data[8,8,0],
         $game_map.data[7,8,2],$game_map.data[8,8,2]]
    need(top==[1993,1093,1092,0,0],"A paleta stock ou área vazia do topo mudou")
    n,lift=Q.deny(scene,z,[8,5],8,[8,4],1993); legs<<n

    Q.phase("LIGHTHOUSE_LIGHT_ROOM_NATIVE_DESCENT")
    down=Q.cross(scene,z,1,[9,10],v,[10,11],2)
    Q.room(v,lower,[17,17],[1,2],factory)
    legs<<down["steps"]
    legs<<O.dry_walk(home)
    audit=O.autosave_audit
    stats=[audit[:steps],audit[:walk],audit[:bumps].size,audit[:thresholds].size,Dir.children(SaveData::SAVE_DIR).size]
    need(legs==[8,2,7,6,11] && stats==[36,34,2,0,0] && O.position==home &&
      $player.autosave_steps==36 && $stats.distance_walked-dist==34 && $stats.bump_count-bumps==2 &&
      $stats.surf_count==surf && $stats.distance_surfed==wet &&
      audit[:bumps]==[[v,9,9],[z,8,5]] && audit[:landings].empty? &&
      $game_system.save_count==audit[:save_count] && Q.stock_world? && $player.party.empty? &&
      $player.badges==badges && Marshal.dump($bag)==bag && Marshal.dump($game_switches)==switches &&
      lower_tiles.map { |p| $game_map.data[*p,2] }==alt && $map_factory.equal?(factory) &&
      factory.maps.compact.map(&:map_id)==[v] && !$game_temp.player_transferring && !pbMapInterpreter.running?,
      "Retorno ou estado divergiu: #{legs.inspect} #{stats.inspect}")
    O.on_foot!
    result=[home,legs,[*up["touched"],*up["arrived"]],[*down["touched"],*down["arrived"]],
      alternate+lift,O.position,alt+top,stats]
    File.binwrite(out,(["JOHTO_OLIVINE_LIGHTHOUSE_LIGHT_ROOM_RESULT_V1",token]+result.map { |row| row.join(",") }).join(LF)+LF)
  ensure
    O.instance_variable_set(:@autosave_audit,nil)
    scene.dispose if scene
  end
end
