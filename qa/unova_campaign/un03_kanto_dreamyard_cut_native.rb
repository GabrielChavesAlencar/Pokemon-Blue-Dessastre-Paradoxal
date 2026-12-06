module BlueUnovaKantoCutQA
  DIRS={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.freeze

  def self.map(raw,palette)
    raise "invalid detached specimen" unless raw.is_a?(RPG::Map) && raw.tileset_id==1 &&
        raw.events.empty? && raw.encounter_list.empty?
    map=Game_Map.new
    raise "unexpected mounted map" unless map.map_id==0
    map.instance_variable_set(:@map,raw)
    map.instance_variable_set(:@events,{})
    map.instance_variable_set(:@passages,palette.passages)
    map.instance_variable_set(:@priorities,palette.priorities)
    map.instance_variable_set(:@terrain_tags,palette.terrain_tags)
    map
  end

  def self.distance(map,a,b)
    seen={a=>0}
    queue=[a]
    until queue.empty?
      xy=queue.shift
      return seen.fetch(xy) if xy==b
      DIRS.each do |d,(dx,dy)|
        nxt=[xy[0]+dx,xy[1]+dy]
        next if seen.key?(nxt) || !map.valid?(*nxt)
        next unless map.passableStrict?(*xy,d) && map.passableStrict?(*nxt,10-d)
        seen[nxt]=seen.fetch(xy)+1
        queue<<nxt
      end
    end
    nil
  end

  def self.prove(profile)
    cfg=load_data("QA_UnovaKantoCut/probe.dat")
    nonce=ENV.fetch("BLUE_UNOVA_KANTO_NONCE")
    raise "wrong scratch nonce" unless cfg.fetch("nonce")==nonce
    palette=cfg.fetch("palette")
    a=load_data("QA_UnovaKantoCut/closed.dat")
    b=load_data("QA_UnovaKantoCut/open.dat")
    c=load_data("QA_UnovaKantoCut/city.dat")
    yard=map(a,palette)
    city=map(c,palette)
    west=[17,12]
    east=[19,12]
    tree=[18,12]
    entrance=[1,12]
    munna=[26,12]
    fennel=[8,15]
    city_port=[34,10]
    approach=distance(yard,entrance,west)
    raise "blocked tree could be bypassed" unless approach==16 &&
      distance(yard,entrance,munna).nil? && distance(yard,munna,entrance).nil? &&
      distance(yard,west,east).nil? && DIRS.keys.none? { |direction| yard.passableStrict?(*tree,direction) }
    delta=[]
    a.width.times do |x|
      a.height.times do |y|
        3.times { |z| delta<<[x,y,z] unless a.data[x,y,z]==b.data[x,y,z] }
      end
    end
    raise "unexpected cells changed" unless delta==[[18,12,1]]
    # Apply only the one proved mutation to the same Game_Map's data.
    # No Cut handler is installed or called in this geometry-only test.
    a.data[18,12,1]=b.data[18,12,1]
    there=distance(yard,entrance,munna)
    back=distance(yard,munna,entrance)
    outside=distance(city,city_port,fennel)
    city_back=distance(city,fennel,city_port)
    raise "open path or return differs" unless [there,back,outside,city_back]==[25,25,31,31] &&
       distance(yard,west,east)==2 && yard.map_id==0 && city.map_id==0
    File.binwrite(File.join(profile,"proof.txt"),[nonce,approach,there,back,outside,city_back,delta.length].join(","))
  end
end

begin
  $DEBUG=false
  BlueUnovaKantoCutQA.prove(File.realpath(ENV.fetch("BLUE_UNOVA_KANTO_PROFILE")))
rescue Exception=>err
  File.binwrite(File.join(ENV.fetch("BLUE_UNOVA_KANTO_PROFILE"),"error.txt"),err.full_message)
  exit! 1
end
exit
