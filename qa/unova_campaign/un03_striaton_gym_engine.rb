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

  def self.prove(profile)
    cfg=load_data(FIXTURE+"/layout.dat")
    nonce=ENV.fetch("BLUE_UNOVA_NATIVE_NONCE")
    need(cfg.fetch("nonce")==nonce && nonce.match?(/\A[0-9a-f]{32}\z/) &&
         Dir.empty?(File.join(profile,"saves")),"invalid private specimen")
    tiles=load_data(FIXTURE+"/tiles.dat")
    distances=[]
    count=0
    cfg.fetch("states").each_with_index do |mask,n|
      raw=load_data(FIXTURE+"/curtain-#{n}.dat")
      need(raw.is_a?(RPG::Map) && raw.width==23 && raw.height==31 &&
           raw.events.empty? && raw.encounter_list.empty? && raw.tileset_id==1,"invalid native specimen")
      palette=tiles.fetch(raw.tileset_id)
      probe=map_probe(raw,tiles)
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
    circuit=prove_circuit(cfg.fetch("circuit"),tiles)
    roster=prove_rosters
    File.open(File.join(profile,"collision.txt"),"wbx") do |out|
      out.write([nonce,count,distances.join(":"),Dir.children(File.join(profile,"saves")).length,*circuit,*roster].join(","))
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
