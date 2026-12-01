# Disposable native-only circuit, not a story guard or release fixture.
module JohtoAzaleaApproachNativeCheck
  O=JohtoOpeningNativeCheck
  STEPS=[16,15,14,3,4,14,1,14,3,4,14,14,16].freeze

  def self.cross_native(scene, src, n, threshold, dest, arrival, face, steps)
    ev=$game_map.events.fetch(n)
    O.require!(ev.list.map(&:code)==[201,0] && ev.list.first.parameters==[0,dest,*arrival,face,0],
               "Johto Slowpoke QA: a soleira mudou ou executa progresso")
    data={"source"=>src,"event"=>n,"threshold"=>threshold,"destination"=>dest,"arrival"=>arrival}
    actual=O.cross(scene,data,dry:true)
    O.require!(actual["steps"]==steps && actual["touched"]==[src,*threshold] &&
               $game_player.direction==face,"Johto Slowpoke QA: porta, passos ou direção divergente")
    [src,n,*actual["touched"][1,2],*actual["arrived"],face,steps]
  end

  def self.loop_well(scene,a,c,b,first,steps)
    into_chamber=cross_native(scene,a,1,[49,20],c,[23,14],2,first)
    steps << first
    into_floor=cross_native(scene,c,1,[15,16],b,[34,30],8,14)
    steps << 14
    landmark=[b,33,28]
    steps << O.dry_walk(landmark)
    O.require!(O.position==landmark && $game_map.events.keys==[1],
               "Johto Slowpoke QA: marco ou escopo B1F incorreto")
    out_floor=cross_native(scene,b,1,[34,31],c,[15,17],2,4)
    steps << 4
    out_chamber=cross_native(scene,c,2,[23,13],a,[49,21],2,14)
    steps << 14
    [into_chamber,into_floor,landmark,out_floor,out_chamber]
  end

  def self.run(config,result)
    input=File.binread(config,400).split("\n",-1)
    O.require!(input.length==4 && input[0]=="JOHTO_SLOWPOKE_WELL_CONFIG_V1" &&
               input[1].match?(/\A[a-f0-9]{24}\z/) && input[3]=="",
               "Johto Slowpoke QA: wire inválido")
    ids=O.integers(input[2],4)
    r,a,c,b=ids
    spawn,edge_r,edge_a=[[r,12,31],[r,0,35],[a,57,27]]
    O.require!(ids.uniq.length==4 && ids.all? { |id| (800...1000).cover?(id) } &&
               [$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==spawn &&
               !defined?(BlueJohtoAzalea),
               "Johto Slowpoke QA: no runtime da história, somente geometria efêmera")
    O.start_new
    initial=O.position
    O.require!(initial==spawn && !$DEBUG && !$game_switches[96] && $player.party.empty? &&
               ($player.autosave_steps || 0)==0 && Dir.empty?(SaveData::SAVE_DIR) &&
               $game_map.events.empty?,
               "Johto Slowpoke QA: estado inicial, mapa ou save não está isolado")
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    O.begin_autosave_audit(0)
    steps=[O.dry_walk(edge_r)]
    west=O.cross_pbs(scene,edge_r,edge_a,4)
    O.require!($game_map.data[49,20,2]==2625 && $game_map.events.keys==[1],
               "Johto Slowpoke QA: arte da escada exterior ou porta geográfica mudou")
    circuits=loop_well(scene,a,c,b,15,steps)+loop_well(scene,a,c,b,1,steps)
    steps << O.dry_walk(edge_a)
    east=O.cross_pbs(scene,edge_a,edge_r,6)
    steps << O.dry_walk(spawn)
    audit=O.autosave_audit
    O.require!(steps==STEPS && initial==O.position &&
               [audit[:steps],audit[:walk],audit[:bumps],audit[:landings],audit[:thresholds]]==[134,134,[],[],[]] &&
               $player.autosave_steps==134 && $game_system.save_count==audit[:save_count] &&
               $player.party.empty? && Dir.empty?(SaveData::SAVE_DIR),
               "Johto Slowpoke QA: rota, callback, equipe ou saves divergiram")
    rows=[initial,west,*circuits,east,O.position,steps,[audit[:steps]]]
    File.binwrite(result,(["JOHTO_SLOWPOKE_WELL_RESULT_V1",input[1]]+
                          rows.map { |x| x.join(",") }).join("\n")+"\n")
  ensure
    O.instance_variable_set(:@autosave_audit,nil)
    scene.dispose if scene
  end
end
