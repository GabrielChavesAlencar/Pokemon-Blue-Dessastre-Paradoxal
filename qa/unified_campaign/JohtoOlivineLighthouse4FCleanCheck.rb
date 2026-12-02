# Real eastern 3F/4F reversible path; zero story, native actors or upper access.
load "Data/blue-johto-lighthouse-2f-v57-verified.rb"
module JohtoOlivineLighthouse4FCleanCheck
  Q=JohtoOlivineLighthouse2FCleanCheck
  O=Q::O
  LF=Q::LF
  def self.need(ok,msg); O.require!(ok,"Farol 4F QA: #{msg}"); end

  def self.decode(raw)
    ls=raw.split(LF,-1)
    need(ls.size==4 && ls[0]=="JOHTO_OLIVINE_LIGHTHOUSE_4F_CONFIG_V1" && ls[3]=="" &&
         ls[1].bytesize==24 && ls[1].delete("0123456789abcdef").empty?,"Wire inválido")
    ids=O.integers(ls[2],5)
    need(ids.uniq.size==5 && ids.all? { |n| (800...1000).cover?(n) },"IDs fora de QA")
    [ls[1],ids]
  end

  def self.tiles(coords)
    coords.map { |xy| $game_map.data[*xy,2] }
  end

  def self.run(cfg,out)
    token,(c,l,s,t,u)=decode(File.binread(cfg,221))
    home=[t,13,8]
    lower="Olivine Lighthouse 3F Clean-Room QA"
    higher="Olivine Lighthouse 4F Clean-Room QA"
    Q.phase("LIGHTHOUSE_4F_PRIOR_3F_DRY_START")
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
      !defined?(BlueRegions) && !defined?(BlueJohtoOlivineCianwood) && !$DEBUG,"Início fora de QA")
    O.start_new
    factory=$map_factory
    Q.room(t,lower,[17,21],[1,2],factory)
    three=[[10,7],[10,6],[6,7],[8,18]]
    from_tiles=tiles(three)
    need(O.position==home && from_tiles==[1092,2289,2297,1993] &&
      $game_map.data[6,6,2]==2289 && $player.party.empty? && ($player.autosave_steps||0)==0 &&
      Dir.empty?(SaveData::SAVE_DIR) && !$game_switches[96] && !$game_switches[97],
      "Início não é 3F com uma única abertura leste")
    dist=$stats.distance_walked; bumps=$stats.bump_count; wet=$stats.distance_surfed; surf=$stats.surf_count
    bag=Marshal.dump($bag); switches=Marshal.dump($game_switches); badges=$player.badges.dup
    scene=Scene_Map.new; $scene=scene; scene.createSpritesets; Graphics.transition(0)
    O.begin_autosave_audit(0)
    n,terrace=Q.deny(scene,t,[8,17],2,[8,18],1993)
    legs=[n]
    n,west=Q.deny(scene,t,[6,8],8,[6,7],2297); legs<<n

    Q.phase("LIGHTHOUSE_4F_NATIVE_EAST_STAIR_UP")
    up=Q.cross(scene,t,2,[10,7],u,[10,8],2)
    Q.room(u,higher,[17,17],[1],factory)
    legs<<up["steps"]
    upper_tiles=tiles([[6,7],[3,5],[3,4]])
    need(upper_tiles==[2297,2297,2289],"As duas passagens futuras não estão montadas como barreiras")

    Q.phase("LIGHTHOUSE_4F_NATIVE_FUTURE_LANES_CLOSED")
    n,west_upper=Q.deny(scene,u,[6,8],8,[6,7],2297); legs<<n
    n,fifth=Q.deny(scene,u,[3,6],8,[3,5],2297); legs<<n

    Q.phase("LIGHTHOUSE_4F_NATIVE_EAST_STAIR_DOWN")
    down=Q.cross(scene,u,1,[10,7],t,[10,8],2)
    Q.room(t,lower,[17,21],[1,2],factory)
    legs<<down["steps"]
    legs<<O.dry_walk(home)
    audit=O.autosave_audit
    stats=[audit[:steps],audit[:walk],audit[:bumps].size,audit[:thresholds].size,Dir.children(SaveData::SAVE_DIR).size]
    need(legs==[14,11,5,4,5,10,3] && stats==[56,52,4,0,0] && O.position==home &&
      $player.autosave_steps==56 && $stats.distance_walked-dist==52 && $stats.bump_count-bumps==4 &&
      $stats.surf_count==surf && $stats.distance_surfed==wet &&
      audit[:bumps]==[[t,8,17],[t,6,8],[u,6,8],[u,3,6]] && audit[:landings].empty? &&
      $game_system.save_count==audit[:save_count] && Q.stock_world? && $player.party.empty? &&
      $player.badges==badges && Marshal.dump($bag)==bag && Marshal.dump($game_switches)==switches &&
      tiles(three)==from_tiles && $map_factory.equal?(factory) &&
      factory.maps.compact.map(&:map_id)==[t] && !$game_temp.player_transferring && !pbMapInterpreter.running?,
      "Retorno ou estado divergiu: #{legs.inspect} #{stats.inspect}")
    O.on_foot!
    result=[home,legs,[*up["touched"],*up["arrived"]],[*down["touched"],*down["arrived"]],
      terrace+west+west_upper+fifth,O.position,from_tiles+upper_tiles,stats]
    File.binwrite(out,(["JOHTO_OLIVINE_LIGHTHOUSE_4F_RESULT_V1",token]+result.map { |row| row.join(",") }).join(LF)+LF)
  ensure
    O.instance_variable_set(:@autosave_audit,nil)
    scene.dispose if scene
  end
end
