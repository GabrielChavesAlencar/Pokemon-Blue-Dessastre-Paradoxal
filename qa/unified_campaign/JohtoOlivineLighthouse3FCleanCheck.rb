# Real reciprocal clean-room 2F/3F lane, all unused climbs stay sealed.
load "Data/blue-johto-lighthouse-2f-v57-verified.rb"
module JohtoOlivineLighthouse3FCleanCheck
  Q=JohtoOlivineLighthouse2FCleanCheck
  O=Q::O
  LF=Q::LF
  def self.need(ok,msg); O.require!(ok,"Farol 3F QA: #{msg}"); end

  def self.decode(raw)
    ls=raw.split(LF,-1)
    need(ls.size==4 && ls[0]=="JOHTO_OLIVINE_LIGHTHOUSE_3F_CONFIG_V1" && ls[3]=="" &&
         ls[1].bytesize==24 && ls[1].delete("0123456789abcdef").empty?,"Wire inválido")
    ids=O.integers(ls[2],4)
    need(ids.uniq.size==4 && ids.all? { |n| (800...1000).cover?(n) },"IDs fora de QA")
    [ls[1],ids]
  end

  def self.run(cfg,out)
    token,(c,l,s,t)=decode(File.binread(cfg,221))
    home=[s,5,4]
    floor2="Olivine Lighthouse 2F Clean-Room QA"
    floor3="Olivine Lighthouse 3F Clean-Room QA"
    Q.phase("LIGHTHOUSE_3F_PRIOR_2F_DRY_START")
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
      !defined?(BlueRegions) && !defined?(BlueJohtoOlivineCianwood) && !$DEBUG,"Início fora de QA")
    O.start_new
    factory=$map_factory
    Q.room(s,floor2,[17,17],[1,2],factory)
    two=[$game_map.data[13,5,2],$game_map.data[13,6,2]]
    need(O.position==home && two==[2289,1092] && $player.party.empty? &&
      ($player.autosave_steps||0)==0 && Dir.empty?(SaveData::SAVE_DIR) && !$game_switches[96] && !$game_switches[97],
      "Início não é o degrau prévio com uma única adaptação")
    dist=$stats.distance_walked; bumps=$stats.bump_count; wet=$stats.distance_surfed; surf=$stats.surf_count
    bag=Marshal.dump($bag); switches=Marshal.dump($game_switches); badges=$player.badges.dup
    scene=Scene_Map.new; $scene=scene; scene.createSpritesets; Graphics.transition(0)
    O.begin_autosave_audit(0)
    n,alternate=Q.deny(scene,s,[12,5],6,[13,5],2289)
    legs=[n]

    Q.phase("LIGHTHOUSE_3F_NATIVE_RECIPROCAL_STAIR_UP")
    up=Q.cross(scene,s,2,[13,6],t,[13,8],2)
    Q.room(t,floor3,[17,21],[1],factory)
    legs<<up["steps"]
    three=[[10,7],[6,7],[8,18]].map { |xy| $game_map.data[*xy,2] }
    need(three==[2297,2297,1993] && [$game_map.data[10,6,2],$game_map.data[6,6,2]]==[2289,2289],
      "Barreiras da 3F não correspondem aos dois pares e ao terraço")

    Q.phase("LIGHTHOUSE_3F_NATIVE_FUTURE_LANES_CLOSED")
    n,east=Q.deny(scene,t,[10,8],8,[10,7],2297); legs<<n
    n,west=Q.deny(scene,t,[6,8],8,[6,7],2297); legs<<n
    n,terrace=Q.deny(scene,t,[8,17],2,[8,18],1993); legs<<n

    Q.phase("LIGHTHOUSE_3F_NATIVE_RECIPROCAL_STAIR_DOWN")
    down=Q.cross(scene,t,1,[13,7],s,[12,6],4)
    Q.room(s,floor2,[17,17],[1,2],factory)
    legs<<down["steps"]
    legs<<O.dry_walk(home)
    audit=O.autosave_audit
    stats=[audit[:steps],audit[:walk],audit[:bumps].size,audit[:thresholds].size,Dir.children(SaveData::SAVE_DIR).size]
    need(legs==[8,2,3,4,11,15,9] && stats==[56,52,4,0,0] && O.position==home &&
      $player.autosave_steps==56 && $stats.distance_walked-dist==52 && $stats.bump_count-bumps==4 &&
      $stats.surf_count==surf && $stats.distance_surfed==wet &&
      audit[:bumps]==[[s,12,5],[t,10,8],[t,6,8],[t,8,17]] && audit[:landings].empty? &&
      $game_system.save_count==audit[:save_count] && Q.stock_world? && $player.party.empty? &&
      $player.badges==badges && Marshal.dump($bag)==bag && Marshal.dump($game_switches)==switches &&
      [$game_map.data[13,5,2],$game_map.data[13,6,2]]==two &&
      $map_factory.equal?(factory) && factory.maps.compact.map(&:map_id)==[s] &&
      !$game_temp.player_transferring && !pbMapInterpreter.running?,
      "Retorno ou estado divergiram: #{legs.inspect} #{stats.inspect}")
    O.on_foot!
    result=[home,legs,[*up["touched"],*up["arrived"]],[*down["touched"],*down["arrived"]],
      alternate+east+west+terrace,O.position,two+three,stats]
    File.binwrite(out,(["JOHTO_OLIVINE_LIGHTHOUSE_3F_RESULT_V1",token]+result.map { |r| r.join(",") }).join(LF)+LF)
  ensure
    O.instance_variable_set(:@autosave_audit,nil)
    scene.dispose if scene
  end
end
