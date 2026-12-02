# Real geometric 4F/5F reversible path; zero story, native actors or upper access.
load "Data/blue-johto-lighthouse-2f-v57-verified.rb"
module JohtoOlivineLighthouse5FCleanCheck
  Q=JohtoOlivineLighthouse2FCleanCheck
  O=Q::O
  LF=Q::LF
  def self.need(ok,msg); O.require!(ok,"Farol 5F QA: #{msg}"); end

  def self.decode(raw)
    ls=raw.split(LF,-1)
    need(ls.size==4 && ls[0]=="JOHTO_OLIVINE_LIGHTHOUSE_5F_CONFIG_V1" && ls[3]=="" &&
         ls[1].bytesize==24 && ls[1].delete("0123456789abcdef").empty?,"Wire inválido")
    ids=O.integers(ls[2],6)
    need(ids.uniq.size==6 && ids.all? { |n| (800...1000).cover?(n) },"IDs fora de QA")
    [ls[1],ids]
  end

  def self.tiles(coords)
    coords.map { |xy| $game_map.data[*xy,2] }
  end

  def self.run(cfg,out)
    token,(c,l,s,t,u,v)=decode(File.binread(cfg,221))
    home=[u,10,8]
    lower="Olivine Lighthouse 4F Clean-Room QA"
    higher="Olivine Lighthouse 5F Clean-Room QA"
    Q.phase("LIGHTHOUSE_5F_PRIOR_4F_DRY_START")
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
      !defined?(BlueRegions) && !defined?(BlueJohtoOlivineCianwood) && !$DEBUG,"Início fora de QA")
    O.start_new
    factory=$map_factory
    Q.room(u,lower,[17,17],[1,2],factory)
    four=[[3,5],[3,4],[6,7]]
    from_tiles=tiles(four)
    need(O.position==home && from_tiles==[1092,2289,2297] && $player.party.empty? && ($player.autosave_steps||0)==0 &&
      Dir.empty?(SaveData::SAVE_DIR) && !$game_switches[96] && !$game_switches[97],
      "Início não é 4F com uma única abertura")
    dist=$stats.distance_walked; bumps=$stats.bump_count; wet=$stats.distance_surfed; surf=$stats.surf_count
    bag=Marshal.dump($bag); switches=Marshal.dump($game_switches); badges=$player.badges.dup
    scene=Scene_Map.new; $scene=scene; scene.createSpritesets; Graphics.transition(0)
    O.begin_autosave_audit(0)
    n,west=Q.deny(scene,u,[6,8],8,[6,7],2297)
    legs=[n]

    Q.phase("LIGHTHOUSE_5F_NATIVE_STAIR_UP")
    up=Q.cross(scene,u,2,[3,5],v,[4,6],2)
    Q.room(v,higher,[17,17],[1],factory)
    legs<<up["steps"]
    upper_tiles=tiles([[10,10],[10,9]])
    need(upper_tiles==[2297,2289],"As duas entradas do topo não estão fechadas")

    Q.phase("LIGHTHOUSE_5F_NATIVE_LIGHT_ROOM_STAYS_CLOSED")
    n,light1=Q.deny(scene,v,[10,11],8,[10,10],2297); legs<<n
    n,light2=Q.deny(scene,v,[9,9],6,[10,9],2289); legs<<n

    Q.phase("LIGHTHOUSE_5F_NATIVE_STAIR_DOWN")
    down=Q.cross(scene,v,1,[4,5],u,[3,6],2)
    Q.room(u,lower,[17,17],[1,2],factory)
    legs<<down["steps"]
    legs<<O.dry_walk(home)
    audit=O.autosave_audit
    stats=[audit[:steps],audit[:walk],audit[:bumps].size,audit[:thresholds].size,Dir.children(SaveData::SAVE_DIR).size]
    need(legs==[4,6,11,3,9,9] && stats==[45,42,3,0,0] && O.position==home &&
      $player.autosave_steps==45 && $stats.distance_walked-dist==42 && $stats.bump_count-bumps==3 &&
      $stats.surf_count==surf && $stats.distance_surfed==wet &&
      audit[:bumps]==[[u,6,8],[v,10,11],[v,9,9]] && audit[:landings].empty? &&
      $game_system.save_count==audit[:save_count] && Q.stock_world? && $player.party.empty? &&
      $player.badges==badges && Marshal.dump($bag)==bag && Marshal.dump($game_switches)==switches &&
      tiles(four)==from_tiles && $map_factory.equal?(factory) &&
      factory.maps.compact.map(&:map_id)==[u] && !$game_temp.player_transferring && !pbMapInterpreter.running?,
      "Retorno ou estado divergiu: #{legs.inspect} #{stats.inspect}")
    O.on_foot!
    result=[home,legs,[*up["touched"],*up["arrived"]],[*down["touched"],*down["arrived"]],
      west+light1+light2,O.position,from_tiles+upper_tiles,stats]
    File.binwrite(out,(["JOHTO_OLIVINE_LIGHTHOUSE_5F_RESULT_V1",token]+result.map { |row| row.join(",") }).join(LF)+LF)
  ensure
    O.instance_variable_set(:@autosave_audit,nil)
    scene.dispose if scene
  end
end
