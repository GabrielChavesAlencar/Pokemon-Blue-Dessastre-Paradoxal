module BlueUnovaKantoGym
  DIRS={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.freeze

  def self.distance(map,a,b)
    seen={a=>0}
    queue=[a]
    until queue.empty?
      xy=queue.shift
      return seen[xy] if xy==b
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
    cfg=load_data("QA_UnovaKantoGym/probe.dat")
    nonce=ENV.fetch("BLUE_UNOVA_KANTO_NONCE")
    rows=cfg.fetch("rows")
    raise "wrong detached configuration" unless cfg.fetch("nonce")==nonce && rows.keys.sort==%w[0 1 2]
    palette=cfg.fetch("palette")
    cells=0
    borders=0
    paths=[]
    checked=0
    rows.keys.sort.each do |name|
      raw=load_data("QA_UnovaKantoGym/#{name}.dat")
      raise "specimen must not contain events" unless raw.is_a?(RPG::Map) && raw.events.empty? && raw.encounter_list.empty? && raw.tileset_id==14
      map=Game_Map.new
      raise "specimen unexpectedly mounted" unless map.map_id==0
      map.instance_variable_set(:@map,raw)
      map.instance_variable_set(:@events,{})
      map.instance_variable_set(:@passages,palette.passages)
      map.instance_variable_set(:@priorities,palette.priorities)
      map.instance_variable_set(:@terrain_tags,palette.terrain_tags)
      mask,a,b,expected_ports,steps,checks=rows.fetch(name)
      ports=[]
      raw.height.times do |y|
        raw.width.times do |x|
          actual=DIRS.keys.map { |d| map.passableStrict?(x,y,d) }
          unless actual.all? { |v| v==mask.fetch(x+y*raw.width) }
            stack=(0..2).map { |z| raw.data[x,y,z] }
            rules=stack.map { |s| [palette.passages[s],palette.priorities[s],palette.terrain_tags[s]] }
            raise "passage mismatch #{name} #{[x,y]} #{actual} tiles #{stack} rules #{rules}"
          end
          ports<<[x,y] if actual.all? && (x==0 || y==0 || x==raw.width-1 || y==raw.height-1)
          cells+=1
        end
      end
      raise "new border exit" unless ports.sort==expected_ports
      borders+=ports.size
      lengths=[distance(map,a,b),distance(map,b,a)]
      raise "return route differs" unless lengths==[steps,steps] && map.map_id==0 && map.events.empty?
      checks.each do |point, expected|
        raise "guide/plate path differs in state #{name}: #{point}" unless
          distance(map,a,point)==expected && distance(map,point,a)==expected
        checked+=2
      end
      paths<<lengths.map { |x| x.nil? ? "-" : x }.join(":")
    end
    File.binwrite(File.join(profile,"proof.txt"),[nonce,cells,borders,checked,*paths].join(","))
  end
end
begin
  $DEBUG=false
  BlueUnovaKantoGym.prove(File.realpath(ENV.fetch("BLUE_UNOVA_KANTO_PROFILE")))
rescue Exception => err
  File.binwrite(File.join(ENV.fetch("BLUE_UNOVA_KANTO_PROFILE"),"error.txt"),err.full_message)
  exit! 1
end
exit
