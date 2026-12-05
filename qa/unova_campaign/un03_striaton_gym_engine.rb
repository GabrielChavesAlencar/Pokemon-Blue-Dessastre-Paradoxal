# Actual RGSS Game_Map passage checker on unindexed, private memory probes.
module BlueUnovaNativeGym
  FIXTURE="QA_UnovaGymSpecimen"
  DIRS={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.freeze

  def self.need(ok,message)
    raise message unless ok
  end

  def self.distance(probe,a,b)
    seen={a=>0}
    queue=[a]
    until queue.empty?
      xy=queue.shift
      return seen[xy] if xy==b
      DIRS.each do |d,(dx,dy)|
        nxt=[xy[0]+dx,xy[1]+dy]
        next if seen.key?(nxt) || !probe.valid?(*nxt)
        next unless probe.passableStrict?(*xy,d) && probe.passableStrict?(*nxt,10-d)
        seen[nxt]=seen[xy]+1
        queue<<nxt
      end
    end
    nil
  end

  def self.map_probe(raw,tiles)
    need(raw.is_a?(RPG::Map) && raw.events.empty? && raw.encounter_list.empty? &&
         raw.tileset_id==1,"invalid native specimen")
    palette=tiles.fetch(raw.tileset_id)
    probe=Game_Map.new
    need(probe.map_id==0,"unindexed probe was mounted")
    probe.instance_variable_set(:@map,raw)
    probe.instance_variable_set(:@events,{})
    probe.instance_variable_set(:@passages,palette.passages)
    probe.instance_variable_set(:@priorities,palette.priorities)
    probe.instance_variable_set(:@terrain_tags,palette.terrain_tags)
    probe
  end

  def self.prove_circuit(cfg,tiles)
    probes={}
    cells=0
    cfg.fetch("masks").each do |name,mask|
      need(%w[route city gym yard route-closed].include?(name),"wrong circuit alias")
      raw=load_data(FIXTURE+"/circuit-#{name}.dat")
      probe=map_probe(raw,tiles)
      probes[name]=probe
      raw.height.times do |y|
        raw.width.times do |x|
          expected=mask.fetch(x+y*raw.width)
          need(DIRS.keys.all? { |d| probe.passableStrict?(x,y,d)==expected },
               "circuit cell #{name} #{[x,y].inspect} has different engine passage")
          cells+=1
        end
      end
    end
    need(probes.size==5 && !probes.fetch("route-closed").passableStrict?(*cfg.fetch("gate_north"),2) &&
         distance(probes.fetch("gym"),cfg.fetch("gym_entry"),cfg.fetch("gym_leader")).nil?,
         "original north or candidate leader opened")
    home=cfg.fetch("start")
    position=home
    legs=cfg.fetch("legs").map do |src,dst,threshold,entry,landing,waypoints,expected|
      probe=probes.fetch(src)
      need(threshold!=entry && distance(probe,threshold,entry)==1 && waypoints.last==threshold,
           "threshold and landing are not independent")
      steps=waypoints.sum do |goal|
        distance=distance(probe,position,goal)
        need(distance && distance>0,"circuit leg became unreachable")
        position=goal
        distance
      end
      need(steps==expected && probes.fetch(dst).passableStrict?(*landing,2),"circuit leg changed")
      position=landing
      steps
    end
    back=distance(probes.fetch("route"),position,home)
    need(legs.size==6 && back==cfg.fetch("home"),"missing southern return")
    [cells,legs.join(":"),back]
  end

  def self.prove_rosters
    Game.initialize
    rows=load_data(FIXTURE+"/bw1-rosters.dat")
    choices={"SNIVY"=>["CHILI",:PANSEAR,:INCINERATE],
             "OSHAWOTT"=>["CILAN",:PANSAGE,:VINEWHIP],
             "TEPIG"=>["CRESS",:PANPOUR,:WATERGUN]}
    need(rows.size==3 && rows.map(&:first).sort==choices.keys.sort,"duplicate or missing gym starter")
    members=0
    moves=0
    rows.each do |starter,leader,items,team|
      chosen,species,attack=choices.fetch(starter)
      need(leader==chosen && items==["POTION"] && GameData::Item.exists?(:POTION),"wrong leader or item")
      expected=[[:LILLIPUP,12,[:BITE,:WORKUP]], [species,14,[attack,:WORKUP]]]
      native=team.map do |id,lv,ids,held|
        need(held.nil?,"unexpected carried item")
        mon=Pokemon.new(id.to_sym,lv)
        mon.moves.replace(ids.map { |move| Pokemon::Move.new(move.to_sym) })
        members+=1
        moves+=mon.moves.length
        [mon.species,mon.level,mon.moves.map(&:id)]
      end
      need(native==expected,"native body of BW1 team differs")
    end
    [rows.size,members,moves]
  end

  # This QA contract drives a fresh native bag, not a map event or a save.
  class DreamyardTrial
    MIST=:UNOVA_QA_DREAM_MIST
    GEAR=:UNOVA_QA_C_GEAR
    attr_reader :bag, :state

    def initialize(bag)
      @bag=bag
      @state={}
    end

    def go(action,location:,region: :UNOVA,compatible: false,outcome: nil)
      return false unless region==:UNOVA && !@state[action]
      prerequisite,item=case action
      when :trio then [location==:gym && outcome==:win,nil]
      when :fennel_cut then [location==:lab && @state[:trio],:HM01]
      when :yard_exterior then [location==:yard,nil]
      when :yard_tree
        [location==:yard && @state[:yard_exterior] && @state[:fennel_cut] &&
         @bag.quantity(:HM01)==1 && compatible,nil]
      when :rescue then [location==:inner_yard && @state[:yard_tree] && outcome==:win,MIST]
      when :fennel_return
        [location==:lab && @state[:rescue] && @bag.quantity(MIST)==1,GEAR]
      else return false
      end
      return false unless prerequisite
      if item
        count=@bag.quantity(item)
        return false if count>1 || (count==1 && item!=:HM01)
        return false if count==0 && !@bag.add(item,1)
        return false unless @bag.quantity(item)==1
      end
      @state[action]=true
    end
  end

  def self.prove_dreamyard
    hm=GameData::Item.get(:HM01)
    need(hm.move==:CUT && GameData::Move.exists?(:CUT),"catalog HM01 does not teach Cut")
    pocket=GameData::Item.get(:TOWNMAP).pocket
    {DreamyardTrial::MIST=>"Dream Mist QA",DreamyardTrial::GEAR=>"C-Gear QA"}.each do |id,label|
      need(!GameData::Item.exists?(id),"scratch key item collides")
      GameData::Item.register({id: id, real_name: label, real_name_plural: label,
        pocket: pocket, price: 0, field_use: 0, battle_use: 0, consumable: false,
        flags: ["KeyItem"], real_description: "QA only"})
      need(GameData::Item.get(id).is_key_item?,"scratch item is not a native key item")
    end
    # This pre-title harness does not load the donor's normal bag UI bootstrap.
    # Make explicit the two storage pockets used by the scratch bags only.
    make_bag=-> do
      bag=PokemonBag.new
      # PokemonBag#pockets rearranges to the menu count on every read.
      # Keep this capacity extension local to the raw scratch storage.
      slots=bag.instance_variable_get(:@pockets)
      need(slots.is_a?(Array),"unexpected native bag storage: #{slots.class}")
      [hm.pocket,pocket].uniq.each do |index|
        need(index.is_a?(Integer) && index>0 && index<=16,"invalid donor item pocket")
        slots[index] ||= []
        need(slots[index].is_a?(Array) && slots[index].empty?,"scratch pocket #{index} is not empty")
      end
      bag
    end
    t=DreamyardTrial.new(make_bag.call)
    foreign=DreamyardTrial.new(make_bag.call)
    need(foreign.bag.add(:HM01,1) && foreign.go(:yard_exterior,location: :yard),
         "could not prepare foreign HM control")
    rejected=[
      [t,:fennel_cut,{location: :lab}],
      [t,:fennel_return,{location: :lab}],
      [t,:trio,{location: :gym,outcome: :loss}],
      [t,:trio,{location: :gym,outcome: :win,region: :KANTO}],
      [foreign,:yard_tree,{location: :yard,compatible: true}],
      [t,:rescue,{location: :inner_yard,outcome: :win}]
    ]
    reject=->(rows) { rows.each { |trial,action,opts| need(!trial.go(action,**opts),"unexpected Dreamyard acceptance: #{action}") }; rows.size }
    denied=reject.call(rejected)
    need(t.go(:yard_exterior,location: :yard),"first outside visit must not require Cut")
    need(t.go(:trio,location: :gym,outcome: :win),"missing Trio contract")
    need(t.go(:fennel_cut,location: :lab) && t.bag.quantity(:HM01)==1,"Fennel HM grant failed")
    denied+=reject.call([[t,:yard_tree,{location: :yard,compatible: false}],
                         [t,:fennel_cut,{location: :lab}]])
    need(t.go(:yard_tree,location: :yard,compatible: true),"correct Cut scenario did not open")
    denied+=reject.call([[t,:rescue,{location: :inner_yard,outcome: :loss}],
                         [t,:fennel_return,{location: :lab}]])
    need(t.go(:rescue,location: :inner_yard,outcome: :win),"Dream Mist was not obtained after rescue")
    denied+=reject.call([[t,:fennel_return,{location: :inner_yard}],
                         [t,:rescue,{location: :inner_yard,outcome: :win}]])
    need(t.go(:fennel_return,location: :lab),"return to Fennel did not grant C-Gear")
    denied+=reject.call([[t,:fennel_return,{location: :lab}]])
    need(foreign.go(:trio,location: :gym,outcome: :win) &&
         foreign.go(:fennel_cut,location: :lab) && foreign.bag.quantity(:HM01)==1 &&
         foreign.go(:yard_tree,location: :yard,compatible: true),"local HM recognition duplicated the existing copy")
    quantities=[:HM01,DreamyardTrial::MIST,DreamyardTrial::GEAR].map { |id| t.bag.quantity(id) }
    need(quantities==[1,1,1] && denied==13 && t.state.size==6,"incorrect terminal state")
    [t.state.size,denied,quantities.join(":")]
  end

  # Adapter contract for a future Fennel event, not a map event or global handler.
  def self.cut_path(state,bag,mon)
    return :region unless state["current"]=="UNOVA"
    return :badge unless BlueRegions.local_achievements(state,"UNOVA").include?("TRIO")
    return :hm unless bag.has?(:HM01)
    result=BlueRegions.field_access(state,"UNOVA","CUT",true)
    return result unless result==:allowed
    return :pokemon unless mon && !mon.egg? && !mon.fainted? && mon.compatible_with_move?(:CUT)
    :allowed
  end

  def self.prove_regional_cut(progress)
    active=Marshal.load(Marshal.dump(progress))
    local=BlueRegions.new_state("UNOVA")
    hm=GameData::Item.get(:HM01)
    pocket=hm.pocket
    bag=PokemonBag.new
    storage=bag.instance_variable_get(:@pockets)
    need(storage.is_a?(Array) && pocket.is_a?(Integer) && pocket>0 && pocket<=16,"invalid QA HM pocket")
    storage[pocket] ||= []
    mon=Pokemon.new(:BULBASAUR,10)
    other=Pokemon.new(:MAGIKARP,10)
    need(mon.compatible_with_move?(:CUT) && !other.compatible_with_move?(:CUT),"wrong party controls")
    empty=cut_path(active,bag,mon)
    need(bag.add(:HM01,1),"no native HM in control bag")
    before=[cut_path(local,bag,mon),cut_path(active,bag,mon)]
    # This is deliberately a testimony from the scratch Fennel step, not a live event.
    active.fetch("field_events")["UNOVA"]=["CUT_LOCAL"]
    after=[cut_path(active,bag,other),cut_path(active,bag,mon)]
    mon.hp=0
    fainted=cut_path(active,bag,mon)
    mon.heal
    migrated=Marshal.load(Marshal.dump(active))
    need(cut_path(migrated,bag,mon)==:allowed,"reload of scratch state lost the local Cut decision")
    migrated["current"]="KANTO"
    foreign=cut_path(migrated,bag,mon)
    need(bag.remove(:HM01,1),"could not remove physical HM in control")
    removed=cut_path(active,bag,mon)
    decisions=[empty,*before,*after,fainted,foreign,removed]
    need(decisions==[:hm,:badge,:event,:pokemon,:allowed,:pokemon,:region,:hm],"regional Cut bypass")
    decisions.join(":")
  end

  def self.prove_one_gym(row, finisher, position, return_point, probe)
    leader=row[1]
    id=(:"UNOVA_QA_#{leader}")
    need(!GameData::TrainerType.exists?(id),"QA trainer type already exists")
    GameData::TrainerType.register({id: id, real_name: "Gym Leader QA", gender: 0,
                                    base_money: 0, skill_level: 32})
    basic_scene=Class.new(Battle::DebugSceneNoVisuals) do
      attr_reader :rounds, :result
      def pbBeginCommandPhase
        @rounds=(@rounds || 0)+1
        raise "scratch battle did not terminate" if @rounds>12
      end
      def pbCommandMenu(*); 0; end
      def pbFightMenu(*)
        raise "scratch move was unusable" unless yield 0
      end
      def pbEndBattle(value); @result=value; end
    end
    $game_switches ||= Game_Switches.new
    $game_variables ||= Game_Variables.new
    $PokemonGlobal ||= PokemonGlobalMetadata.new
    $game_temp ||= Game_Temp.new
    $player=Player.new("QA",id)
    $bag=PokemonBag.new
    order=DreamyardTrial.new($bag)
    progress=BlueRegions.new_state("KANTO")
    BlueRegions.info("KANTO").fetch("milestones").each { |badge| BlueRegions.award(progress,"KANTO",badge) }
    foreign=Marshal.dump(progress)
    need(!BlueRegions.award(progress,"UNOVA","TRIO") && Marshal.dump(progress)==foreign,
         "foreign region awarded Trio")
    progress["current"]="UNOVA"
    baseline=BlueRegions.crystal_total(progress,2)
    before=Marshal.dump(progress)
    badges_before=$player.badges.dup
    need(baseline>=8 && !BlueRegions.allow_specials?(progress,"UNOVA"),"foreign progress unlocked Unova")
    cut_result=nil
    attempts=[[:MAGIKARP,1,:SPLASH],finisher].map do |species,lv,move|
      mon=Pokemon.new(species,lv)
      mon.hp=1 if species==:MAGIKARP
      mon.moves.replace([Pokemon::Move.new(move)])
      $player.party.replace([mon])
      foe=NPCTrainer.new(leader.capitalize,id)
      foe.party.replace(row[3].map do |species,level,moves,_|
        member=Pokemon.new(species.to_sym,level)
        member.moves.replace(moves.map { |id| Pokemon::Move.new(id.to_sym) })
        member
      end)
      foe.items=row[2].map(&:to_sym)
      foe.lose_text="QA"
      foe.win_text="QA"
      scene=basic_scene.new
      battle=Battle.new(scene,$player.party,foe.party,$player,foe)
      battle.items=[foe.items.dup]
      # Direct detached battle, not the Blue campaign wrapper or its economy.
      battle.internalBattle=false
      battle.moneyGain=false
      battle.expGain=false
      decision=nil
      current=return_point
      challenge=->(signal) do
        if signal=="LEADER" && current==position
          need(decision.nil?,"duplicate native gym battle")
          decision=battle.pbStartBattle
        end
      end
      dispatch_detached_gym(probe,"LEADER",&challenge)
      need(decision.nil? && scene.result.nil?,"challenge was accepted from the exit")
      current=position
      dispatch_detached_gym(probe,"LEADER",&challenge)
      need(scene.result==decision && scene.rounds && scene.rounds>0,"native battle was not played")
      won=order.go(:trio,location: :gym,outcome: (decision==1 ? :win : :loss))
      if species==:MAGIKARP
        need(decision==2 && mon.fainted? && !won && order.state.empty? &&
             Marshal.dump(progress)==before && BlueRegions.crystal_total(progress,2)==baseline,
             "loss awarded progress")
      else
        need(decision==1 && foe.party.all?(&:fainted?) && won &&
             !order.go(:trio,location: :gym,outcome: :win),"retry did not grant exactly one local test latch")
        need(BlueRegions.award(progress,"UNOVA","TRIO") && !BlueRegions.award(progress,"UNOVA","TRIO"),
             "shared regional service did not award exactly one Trio")
        copy=Marshal.load(Marshal.dump(progress))
        need(BlueRegions.local_achievements(copy,"UNOVA")==["TRIO"] &&
             BlueRegions.crystal_total(copy,2)==baseline+1 && !BlueRegions.allow_specials?(copy,"UNOVA") &&
             !BlueRegions.award(copy,"UNOVA","TRIO") && $player.badges==badges_before,
             "local Trio, one crystal, or replay policy changed")
        cut_result=prove_regional_cut(copy)
      end
      escape=native_path(probe,position,return_point,[])
      need(escape && escape.size==24,"challenge result blocked the direction back to the exit")
      cell=position
      escape.each do |dir|
        dx,dy=DIRS.fetch(dir)
        goal=[cell[0]+dx,cell[1]+dy]
        need(probe.passableStrict?(*cell,dir) && probe.passableStrict?(*goal,10-dir),
             "challenge exit contains an invalid step")
        cell=goal
      end
      need(cell==return_point,"postbattle walk did not finish at the exit")
      decision
    end
    need(attempts==[2,1] && order.state=={trio:true},"wrong native decision sequence")
    [attempts.join(":"),cut_result]
  end

  def self.prove_gym_loss_retry(position,return_point,probe)
    need(!defined?(BlueRegionData) && !defined?(BlueRegions),"regional fixture would overwrite a loaded service")
    registry=load_data(FIXTURE+"/blue-region-source.dat")
    data=Module.new
    data.const_set(:REGISTRY,registry)
    Object.const_set(:BlueRegionData,data)
    load File.expand_path(FIXTURE+"/blue-regions-source.rb",Dir.pwd)
    rows=load_data(FIXTURE+"/bw1-rosters.dat").to_h { |row| [row[0],row] }
    specs={
      "SNIVY"=>["CHILI",[:BLASTOISE,50,:SURF]],
      "OSHAWOTT"=>["CILAN",[:BLASTOISE,50,:ICEBEAM]],
      "TEPIG"=>["CRESS",[:RAICHU,50,:THUNDERBOLT]]
    }
    need(rows.keys.sort==specs.keys.sort,"wrong battle sample")
    outcomes=specs.map do |starter,(leader,finisher)|
      row=rows.fetch(starter)
      need(row[1]==leader,"starter selected the wrong battle")
      prove_one_gym(row,finisher,position,return_point,probe)
    end
    need(outcomes.map(&:first)==["2:1"]*3 && outcomes.map(&:last).uniq.size==1,"one or more leaders allowed a wrong result")
    [outcomes.map(&:first).join("/"),outcomes.size,3,outcomes.first.last,6,6]
  end

  def self.native_path(probe,a,b,avoid)
    previous={a=>nil}
    queue=[a]
    until queue.empty?
      cell=queue.shift
      if cell==b
        dirs=[]
        while previous[cell]
          cell,dir=previous[cell]
          dirs<<dir
        end
        return dirs.reverse
      end
      DIRS.each do |d,(dx,dy)|
        nxt=[cell[0]+dx,cell[1]+dy]
        next if previous.key?(nxt) || avoid.include?(nxt) || !probe.valid?(*nxt)
        next unless probe.passableStrict?(*cell,d) && probe.passableStrict?(*nxt,10-d)
        previous[nxt]=[cell,d]
        queue<<nxt
      end
    end
    nil
  end

  # Command 355 runs through the native interpreter with no map or event id.
  # The listener exists only until that one interpreter completes.
  def self.detached_gym_signal(name)
    port=@detached_gym_listener
    return false unless port
    port.call(name)
  end

  def self.dispatch_detached_gym(probe,name,&listener)
    need(%w[FIRE WATER GRASS LEADER].include?(name) && !@detached_gym_listener &&
         probe.map_id==0 && probe.events.empty?,"plate command must remain detached")
    prior_map,prior_temp=$game_map,$game_temp
    begin
      $game_map=probe
      $game_temp=Game_Temp.new
      list=[RPG::EventCommand.new(355,0,["BlueUnovaNativeGym.detached_gym_signal(#{name.inspect})"]),
            RPG::EventCommand.new(0,0,[])]
      called=0
      @detached_gym_listener=->(signal) do
        called+=1
        listener.call(signal)
      end
      interpreter=Interpreter.new(0,false)
      interpreter.setup(list,0,0)
      interpreter.update
      need(called==1 && !interpreter.running? && probe.events.empty?,
           "native interpreter did not run exactly one detached plate command")
    ensure
      @detached_gym_listener=nil
      $game_map=prior_map
      $game_temp=prior_temp
    end
  end

  def self.prove_native_plates(probes)
    entry=[11,29]
    leader=[11,5]
    water=[11,22]
    grass=[16,13]
    guide=[6,26]
    wrong1=[6,22]
    wrong2=[6,13]
    need(probes.size==3 && native_path(probes[0],entry,leader,[]).nil? &&
         native_path(probes[0],entry,grass,[]).nil?,"native locked room permits a bypass")
    # Only a physical entry on the proper plate changes the private state.
    pos=entry
    stage=0
    touched=[]
    interpreter_calls=0
    dispatch=->(name) do
      dispatch_detached_gym(probes.fetch(stage),name) do |signal|
        interpreter_calls+=1
        if stage==0 && pos==water && signal=="WATER"
          touched<<signal
          stage=1
        elsif stage==1 && pos==grass && signal=="GRASS"
          touched<<signal
          stage=2
        end
      end
    end
    dispatch.call("GRASS")
    need(stage==0,"remote plate opened a curtain")
    visit=->(goal,avoid=[]) do
      path=native_path(probes.fetch(stage),pos,goal,avoid)
      need(path && path.length>0,"native plate route became unreachable at #{goal.inspect}")
      path.each do |dir|
        dx,dy=DIRS.fetch(dir)
        next_cell=[pos[0]+dx,pos[1]+dy]
        current=probes.fetch(stage)
        need(current.passableStrict?(*pos,dir) && current.passableStrict?(*next_cell,10-dir),
             "native plate progression includes an invalid step")
        pos=next_cell
        dispatch.call("WATER") if stage==0 && pos==water
        dispatch.call("GRASS") if stage==1 && pos==grass
      end
      need(pos==goal,"native movement did not end on its requested tile")
      path.length
    end
    lengths=[]
    lengths<<visit.call(guide,[water,grass])
    lengths<<visit.call(wrong1,[water,grass])
    dispatch.call("FIRE")
    need(stage==0 && native_path(probes[0],pos,entry,[water]),"wrong first plate traps or advances")
    lengths<<visit.call(water,[grass])
    dispatch.call("WATER")
    need(stage==1 && native_path(probes[1],pos,leader,[]).nil?,"one curtain admits the leader")
    lengths<<visit.call(wrong2,[grass])
    dispatch.call("FIRE")
    need(stage==1,"wrong second plate advances")
    lengths<<visit.call(grass)
    dispatch.call("GRASS")
    need(stage==2 && pos!=leader && touched==["WATER","GRASS"],"bad second plate transition")
    lengths<<visit.call(leader)
    challenge_position=pos
    lengths<<visit.call(entry)
    need(pos==entry && lengths==[8,4,5,14,10,13,24],"wrong native plate or exit walk: #{lengths.inspect}")
    need(interpreter_calls==7 && touched.size==2,"detached plate command count changed")
    [[touched.join(":"),lengths.join(":"),interpreter_calls],challenge_position,entry,probes.fetch(stage)]
  end

  def self.prove_dreamyard_walk(tiles)
    views=%w[closed open city].to_h do |mode|
      raw=load_data(FIXTURE+"/dreamyard-stage-#{mode}.dat")
      [mode,map_probe(raw,tiles)]
    end
    closed,opened,city=views.values_at("closed","open","city")
    entrance=[1,12]
    west=[17,12]
    tree=[18,12]
    east=[19,12]
    munna=[26,12]
    return_landing=[34,10]
    fennel=[8,15]
    need(!closed.passableStrict?(*tree,6) && opened.passableStrict?(*tree,6) &&
         native_path(closed,entrance,munna,[]).nil? &&
         native_path(closed,munna,entrance,[]).nil? &&
         native_path(opened,entrance,munna,[tree]).nil?,
         "native Dreamyard barrier can be bypassed")
    follow=->(map,start,goal,expected) do
      directions=native_path(map,start,goal,[])
      need(directions && directions.length==expected,"wrong native Dreamyard path #{goal.inspect}")
      cell=start
      directions.each do |dir|
        dx,dy=DIRS.fetch(dir)
        nxt=[cell[0]+dx,cell[1]+dy]
        need(map.passableStrict?(*cell,dir) && map.passableStrict?(*nxt,10-dir),
             "Dreamyard path uses a blocked direction")
        cell=nxt
      end
      need(cell==goal,"Dreamyard path stopped short")
      directions.length
    end
    need(closed.passableStrict?(*west,4) && closed.passableStrict?(*east,6) &&
         native_path(closed,entrance,west,[]) &&
         native_path(closed,west,entrance,[]) &&
         native_path(opened,entrance,[0,12],[]).length==1 &&
         native_path(city,return_landing,[35,10],[]).length==1,
         "approach or reciprocal seam is blocked")
    steps=[follow.call(opened,entrance,munna,25),follow.call(opened,munna,entrance,25),
           follow.call(city,return_landing,fennel,31)]
    [steps.join(":"),1]
  end

  def self.prove_bianca_palette_fallback(tiles)
    raw=load_data(FIXTURE+"/bianca-blue-room.dat")
    probe=map_probe(raw,tiles)
    need(raw.width==15 && raw.height==11,"fallback room geometry changed")
    arrival=[7,9]
    scene=[7,5]
    door=[7,10]
    actors=[[7,4],[9,4]]
    cells=(0...raw.width).flat_map do |x|
      (0...raw.height).filter_map do |y|
        if (x==0 || x==raw.width-1 || y==0 || y==raw.height-1) && probe.passableStrict?(x,y,2)
          [x,y]
        end
      end
    end
    need(cells==[door] && distance(probe,arrival,door)==1 &&
         distance(probe,arrival,scene)==4 && distance(probe,scene,arrival)==4 &&
         actors.all? { |cell| distance(probe,scene,cell) && distance(probe,cell,arrival) },
         "fallback room does not preserve scene placement and its sole exit")
    [4,4,1]
  end

  def self.prove(profile)
    cfg=load_data(FIXTURE+"/layout.dat")
    nonce=ENV.fetch("BLUE_UNOVA_NATIVE_NONCE")
    need(cfg.fetch("nonce")==nonce && nonce.match?(/\A[0-9a-f]{32}\z/) &&
         Dir.empty?(File.join(profile,"saves")),"invalid private specimen")
    tiles=load_data(FIXTURE+"/tiles.dat")
    distances=[]
    gym_probes=[]
    count=0
    cfg.fetch("states").each_with_index do |mask,n|
      raw=load_data(FIXTURE+"/curtain-#{n}.dat")
      need(raw.is_a?(RPG::Map) && raw.width==23 && raw.height==31 &&
           raw.events.empty? && raw.encounter_list.empty? && raw.tileset_id==1,"invalid native specimen")
      palette=tiles.fetch(raw.tileset_id)
      probe=map_probe(raw,tiles)
      gym_probes<<probe
      raw.height.times do |y|
        raw.width.times do |x|
          expected=mask.fetch(x+y*raw.width)
          actual=DIRS.keys.to_h { |d| [d,probe.passableStrict?(x,y,d)] }
          unless actual.values.all? { |v| v==expected }
            stack=(0..2).map { |layer| raw.data[x,y,layer] }
            rules=stack.map { |id| [palette.passages[id],palette.priorities[id],palette.terrain_tags[id]] }
            method=probe.method(:passableStrict?)
            raise "native collision differs at #{[x,y].inspect} state #{n}: " +
                  "expected=#{expected.inspect} actual=#{actual.inspect} layers=#{stack.inspect} " +
                  "rules=#{rules.inspect} native_method=#{method.owner}:#{method.source_location.inspect}"
          end
          count+=1
        end
      end
      a,b=cfg.values_at("entry","leader")
      dist=distance(probe,a,b)
      need(distance(probe,b,a)==dist && (n<2 ? dist.nil? : dist==24),"wrong physical corridor")
      distances<<(dist || "none")
    end
    plates,challenge_position,exit_position,opened=prove_native_plates(gym_probes)
    circuit=prove_circuit(cfg.fetch("circuit"),tiles)
    roster=prove_rosters
    dreamyard=prove_dreamyard
    yard_walk=prove_dreamyard_walk(tiles)
    fallback_house=prove_bianca_palette_fallback(tiles)
    battle=prove_gym_loss_retry(challenge_position,exit_position,opened)
    File.open(File.join(profile,"collision.txt"),"wbx") do |out|
      out.write([nonce,count,distances.join(":"),Dir.children(File.join(profile,"saves")).length,*circuit,*roster,*dreamyard,*battle,*plates,*yard_walk,*fallback_house].join(","))
    end
  end
end

begin
  $DEBUG=false
  profile=File.realpath(ENV.fetch("BLUE_UNOVA_NATIVE_GYM"))
  BlueUnovaNativeGym.prove(profile)
rescue Exception => error
  File.binwrite(File.join(ENV.fetch("BLUE_UNOVA_NATIVE_GYM"),"error.txt"),error.full_message)
  exit! 1
end
exit
