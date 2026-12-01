# Four stock Player Touch transfers through a staged Union Cave 1F proposal.
module JohtoUnionCaveTrialCheck
  O = JohtoOpeningNativeCheck

  def self.run(config_file,result_file)
    input=File.binread(config_file,400).split("\n",-1)
    O.require!(input.length==4 && input[0]=="JOHTO_UNION_PROPOSAL_CONFIG_V1" &&
               input[1].match?(/\A[a-f0-9]{24}\z/) && input[3]=="",
               "Johto Union QA: configuração inválida")
    r,c=O.integers(input[2],2)
    start=[r,49,17]
    O.require!(r!=c && [r,c].all? { |n| (800...1000).cover?(n) } &&
               [$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==start,
               "Johto Union QA: início fora do overlay efêmero")
    O.start_new
    O.require!(O.position==start && !$DEBUG && !$game_switches[96] && $player.party.empty? &&
               ($player.autosave_steps || 0)==0 && Dir.empty?(SaveData::SAVE_DIR),
               "Johto Union QA: estado inicial não isolado")
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    O.begin_autosave_audit(0)
    plan=[
      [r,1,[49,16],c,[46,26],8,1],
      [c,2,[46,72],r,[12,31],2,112],
      [r,2,[12,30],c,[46,71],8,1],
      [c,1,[46,27],r,[49,17],2,112]
    ]
    witnesses=plan.map do |src,n,trigger,dst,arrival,face,steps|
      ev=$game_map.events.fetch(n)
      O.require!(ev.list.map(&:code)==[201,0] && ev.list.first.parameters==[0,dst,*arrival,face,0],
                 "Johto Union QA: comandos da porta diferentes dos revisados")
      row={"source"=>src,"event"=>n,"threshold"=>trigger,"destination"=>dst,"arrival"=>arrival}
      actual=O.cross(scene,row,dry:true)
      O.require!(actual["steps"]==steps && actual["touched"]==[src,*trigger] && $game_player.direction==face,
                 "Johto Union QA: aproximação seca, porta ou direção divergiu")
      [src,n,*actual.fetch("touched")[1,2],*actual.fetch("arrived"),face,actual.fetch("steps")]
    end
    audit=O.autosave_audit
    O.require!(O.position==start && [audit[:steps],audit[:walk],audit[:bumps],audit[:landings],audit[:thresholds]]==
               [226,226,[],[],[]] && $player.autosave_steps==226 && Dir.empty?(SaveData::SAVE_DIR) &&
               $game_system.save_count==audit[:save_count],
               "Johto Union QA: volta ou contador fora do circuito sem saves")
    rows=[start,*witnesses,O.position,[audit[:steps]]]
    File.binwrite(result_file,(["JOHTO_UNION_PROPOSAL_RESULT_V1",input[1]]+
                               rows.map { |x| x.join(",") }).join("\n")+"\n")
  ensure
    O.instance_variable_set(:@autosave_audit,nil)
    scene.dispose if scene
  end
end
