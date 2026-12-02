# Original Mt. Mortar 1F and Back corridor; no exterior portal.
load "Data/blue-johto-lighthouse-2f-v57-verified.rb"
module JohtoMortarBackPassageCheck
  Q=JohtoOlivineLighthouse2FCleanCheck
  O=Q::O
  LF=Q::LF
  def self.need(ok,msg); O.require!(ok,"Mt. Mortar 1F/Back QA: #{msg}"); end
  def self.decode(raw)
    ls=raw.split(LF,-1)
    need(ls.size==4 && ls[0]=="JOHTO_MORTAR_BACK_PASSAGE_CONFIG_V1" && ls[3]=="" &&
         ls[1].bytesize==24 && ls[1].delete("0123456789abcdef").empty?,"Wire inválido")
    ids=O.integers(ls[2],2)
    need(ids.uniq.size==2 && ids.all? { |id| (800...1000).cover?(id) },"Mapas fora de QA")
    [ls[1],ids]
  end

  def self.check_map(id,back,factory)
    m=$game_map
    label=back ? "Mt. Mortar Original Back 1F Regional QA" : "Mt. Mortar Original Entrance 1F Regional QA"
    dims=[110,100]; tid=29
    need(m.map_id==id && m.name==label && [m.width,m.height]==dims && m.tileset_id==tid &&
      m.events.keys.sort==[1,2] && !m.metadata.outdoor_map && Q.stock_world? &&
      $map_factory.equal?(factory) && factory.maps.compact.map(&:map_id)==[id] &&
      !$game_temp.player_transferring && !pbMapInterpreter.running?,"Recorte do autor mudou")
    O.on_foot!
  end

  def self.tile(x,y)
    [2,1,0].map { |z| $game_map.data[x,y,z] }.reject(&:zero?)
  end

  def self.run(cfg,out)
    token,(f,b)=decode(File.binread(cfg,241))
    home=[f,40,53]; east=[f,76,66]; bw=[36,87]; bc=[58,87]; fc=[62,53]
    Q.phase("MORTAR_BACK_NATIVE_FIRST_ARCH_ENTRY")
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
         !defined?(BlueRegions) && !defined?(BlueJohtoMahogany) && !$DEBUG,"Início fora de QA")
    O.start_new
    factory=$map_factory; check_map(f,false,factory)
    need(O.position==home && $player.party.empty? && ($player.autosave_steps||0)==0 &&
         Dir.empty?(SaveData::SAVE_DIR) && !$game_switches[96] && !$game_switches[97] &&
         tile(40,52)==[590,392] && tile(40,53)==[532],"Primeiro arco não é a aproximação V74")
    bag=Marshal.dump($bag); switches=Marshal.dump($game_switches); badges=$player.badges.dup
    distance=$stats.distance_walked; surf=$stats.distance_surfed; uses=$stats.surf_count; bumps=$stats.bump_count
    scene=Scene_Map.new; $scene=scene; scene.createSpritesets; Graphics.transition(0); O.begin_autosave_audit(0)
    enter=Q.cross(scene,f,1,[40,52],b,bw,8); check_map(b,true,factory)
    legs=[enter["steps"]]
    need(O.position==[b,*bw] && tile(36,88)==[697,927] && tile(36,89)==[705,433,918] &&
         tile(58,88)==[697,927] && tile(58,89)==[705,433,918] && tile(83,89)==[705,433,385] &&
         ![36,58,83].any? { |x| $game_map.passable?(x,89,8,$game_player) },
         "Três portais Back do doador mudaram")

    Q.phase("MORTAR_BACK_NATIVE_DRY_WEST_TO_CENTER")
    center=Q.cross(scene,b,2,[58,88],f,fc,2); check_map(f,false,factory)
    legs<<center["steps"]
    need(O.position==[f,*fc] && tile(62,52)==[590,393] && tile(62,53)==[532],
         "Arco central não corresponde")
    Q.phase("MORTAR_ENTRANCE_NATIVE_APPROACH_EAST_EXIT_LIP")
    legs<<O.dry_walk(east)
    need(O.position==east && tile(76,66)==[697,392] && tile(76,67)==[705,433,384] &&
         !$game_map.passable?(76,67,8,$game_player) && $game_map.events.keys.sort==[1,2] &&
         $game_map.events.values.none? { |e| [e.x,e.y]==[76,66] } && !pbMapInterpreter.running?,
         "Lábio leste não corresponde ou abriu exterior")
    at=[*O.position,*tile(76,66),*tile(76,67)]

    Q.phase("MORTAR_BACK_NATIVE_RECIPROCAL_RETURN")
    back_mid=Q.cross(scene,f,2,[62,52],b,bc,8); check_map(b,true,factory)
    legs<<back_mid["steps"]
    back_west=Q.cross(scene,b,1,[36,88],f,[40,53],2); check_map(f,false,factory)
    legs<<back_west["steps"]
    audit=O.autosave_audit
    stats=[audit[:steps],audit[:walk],audit[:bumps].size,audit[:thresholds].size,Dir.children(SaveData::SAVE_DIR).size]
    need(legs==[1,23,27,28,23] && stats==[102,102,0,0,0] && O.position==home &&
      audit[:landings].empty? && $player.autosave_steps==102 && $stats.distance_walked-distance==102 &&
      $stats.distance_surfed==surf && $stats.surf_count==uses && $stats.bump_count==bumps &&
      $game_system.save_count==audit[:save_count] && $player.party.empty? && $player.badges==badges &&
      Marshal.dump($bag)==bag && Marshal.dump($game_switches)==switches &&
      Q.stock_world? && !defined?(BlueJohtoMahogany),"Retorno ou isolamento divergiram")
    t=->(row,facing) { row["touched"]+row["arrived"]+[facing] }
    rows=[home,legs,t.call(enter,8),t.call(center,2),at,t.call(back_mid,8),t.call(back_west,2),O.position,stats]
    File.binwrite(out,(["JOHTO_MORTAR_BACK_PASSAGE_RESULT_V1",token]+rows.map { |a| a.join(",") }).join(LF)+LF)
  ensure
    O.instance_variable_set(:@autosave_audit,nil)
    scene.dispose if scene
  end
end
