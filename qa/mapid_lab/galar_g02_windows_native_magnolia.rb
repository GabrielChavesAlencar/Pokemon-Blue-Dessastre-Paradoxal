# Disposable hosted Windows proof only. This extends the already authenticated
# post-Mom Route 1 witness. No real file, shared installation or global save.
module BlueGalarG02NativeSonia
  def self.blob(path,want)
    raw=File.binread(path)
    raise "G02 wrong sealed input: #{path}" unless BlueGalarG01Y.sha256(raw)==want
    raw
  end

  # Canonical value comparison of the exact stock map/role and event payloads.
  # Exact Data bytes are independently pinned; no hash of volatile live objects.
  def self.tree(obj,depth=0)
    raise "unexpected cyclic or deep map value" if depth>22
    case obj
    when NilClass,TrueClass,FalseClass,Integer,Float,Symbol then obj
    when String then obj.b
    when Array then obj.map{|x|tree(x,depth+1)}
    when Hash then obj.map{|key,val|[tree(key,depth+1),tree(val,depth+1)]}.sort_by{|r|r[0].to_s}
    when Table
      [obj.xsize,obj.ysize,obj.zsize,Array.new(obj.zsize){|z|
        Array.new(obj.ysize){|y|Array.new(obj.xsize){|x|obj[x,y,z]}}
      }]
    else
      raise "unexpected source map class #{obj.class}" unless obj.class.name.start_with?("RPG::") ||
        ["Color","Tone"].include?(obj.class.name)
      [obj.class.name,obj.instance_variables.sort.map{|k|[k,tree(obj.instance_variable_get(k),depth+1)]}]
    end
  end

  def self.attest(map,role,sha)
    cfg=@maps.fetch(role)
    return false unless map && map.map_id==cfg.fetch(:id) && [map.width,map.height]==cfg.fetch(:size) && sha==cfg.fetch(:sha256)
    physical=role==:town ? @town_runtime_sha : sha
    return false unless physical && BlueGalarG01Y.sha256(File.binread("Data/Map#{map.map_id}.rxdata"))==physical
    return BlueGalarRoute01NativePages.authentic_runtime?(map) if role==:r01
    canonical=@verified.fetch(role)
    current=map.instance_variable_get(:@map)
    return false unless current && tree(current)==canonical
    expected=@event_info.fetch(role)
    return false unless map.events.keys.sort==expected.keys.sort
    expected.all? do |id,(x,y,name,graphic)|
      e=map.events[id]
      e && e.map_id==map.map_id && [e.x,e.y]==[x,y] && e.name==name &&
        e.trigger==0 && e.character_name==graphic
    end
  end

  # Compact canonical JSON for the authored scope digest. Every value here
  # is an ASCII key, an RPGXP integer, a symbol, nil or another such container.
  def self.json(v)
    case v
    when Array then "["+v.map{|x|json(x)}.join(",")+"]"
    when Hash then "{"+v.map{|k,x|json(k.to_s)+":"+json(x)}.join(",")+"}"
    when String,Symbol
      s=v.to_s
      raise "unsupported scope string" unless s.match?(/\A[A-Za-z0-9_.:-]+\z/)
      '"' + s + '"'
    when Integer then v.to_s
    when NilClass then "null"
    else raise "unsupported scope value"
    end
  end

  def self.bind_contact(id,xy,at,face)
    {id:id,xy:xy,approach:at,facing:face}
  end
  def self.bind_edge(at,to,face,contact=nil)
    {depart:at,arrive:to,facing:face,contact:contact}
  end

  # Keep the original Continue harness and Leon page untouched. Merge only
  # the independently compiled 7241 door after the engine authored Leon and
  # before its stock map factory can cache Wedgehurst.
  def self.seed_station!(native,profile)
    manifest=blob(File.join(profile,"g02-manifest.sha"),ENV.fetch("BLUE_GALAR_G02_MANIFEST"))
    t=manifest.lines.map(&:strip)[1]
    staged=Marshal.load(blob(File.join(profile,"g02-town-template.rxdata"),t))
    raw_plain=proc do |m|
      m.instance_variables.reject{|k|k==:@events}.sort.map{|k|[k,tree(m.instance_variable_get(k))]}
    end
    base=BlueGalarG01R::STATION
    e=native.events[base[:id]]
    raise "G02 authored town base changed before door merge" unless native.events.keys==[base[:id]] &&
      staged.events.keys.sort==[7241,7243,7251] && raw_plain.call(native)==raw_plain.call(staged) &&
      e.id==base[:id] && [e.x,e.y]==base[:xy] &&
      e.name==BlueGalarApprovedOpening::ACTOR_NAMES.fetch(:meeting) &&
      e.pages.fetch(0).graphic.character_name==BlueGalarG01R::LEON
    door=staged.events.fetch(7241)
    raise "G02 sealed door is misplaced or not gated" unless [door.id,door.x,door.y,door.name]==
      [7241,45,35,"GALAR_G01I_TO_LAB"] &&
      door.pages.size==1 && door.pages.first.trigger==0 &&
      door.pages.first.list.map(&:code)==[111,201,0,412,0]
    {7243=>[38,21,"GALAR_G01I_TO_CENTER",7098,14,15,8],
      7251=>[55,5,"GALAR_G01I_TO_ROUTE2",7012,8,40,8]}.each do |id,(x,y,name,destination,ax,ay,af)|
      page=staged.events.fetch(id)
      raise "G02 exact additional town contact mismatch" unless [page.id,page.x,page.y,page.name]==[id,x,y,name] &&
        page.pages.size==1 && page.pages.first.trigger==0 &&
        page.pages.first.list.map(&:code)==[111,201,0,412,0] &&
        page.pages.first.list[1].parameters==[0,destination,ax,ay,af,0]
      native.events[id]=page
    end
    native.events[7241]=door
    @seeded_station=tree(native)
    BlueGalarG01W.progress("g02-seeded-exact-town-door-after-native-Leon")
  end

  def self.setup(profile)
    raise "G02 proof can run only in isolated hosted process" unless
      ENV.fetch("GITHUB_ACTIONS")=="true" && ENV.fetch("BLUE_GALAR_L_MODE")=="weald_continue" &&
      File.realpath(File.join(profile,"saves"))==File.realpath(BlueGalarG01W.root) &&
      $player.save_slot=="File A" && BlueGalarG01W.writes.empty?
    body=blob(File.join(profile,"g02-manifest.sha"),ENV.fetch("BLUE_GALAR_G02_MANIFEST"))
    hashes=body.lines.map(&:strip)
    raise "wrong sealed Sonia manifest format" unless hashes.size==11 && hashes.all?{|x| x.match?(/\A[0-9a-f]{64}\z/)}
    m1,m2,m3,m4,m5,m6,catalog,region,stock,save,seal=hashes
    @maps={r01:{id:7011,size:[30,26],sha256:m1},town:{id:7001,size:[56,47],sha256:m2},
           lab:{id:7024,size:[30,18],sha256:m3},center:{id:7098,size:[28,17],sha256:m4},
           r02:{id:7012,size:[52,42],sha256:m5},magnolia:{id:7025,size:[24,18],sha256:m6}}
    blob("Data/Tilesets.rxdata",catalog)
    transitions={from_route1:bind_edge([17,-1],[16,46],8),back_route1:bind_edge([16,47],[17,0],2),
      to_lab:bind_edge([45,36],[14,16],8,bind_contact(7241,[45,35],[45,36],8)),
      from_lab:bind_edge([14,16],[45,36],2,bind_contact(7242,[14,17],[14,16],2)),
      to_center:bind_edge([38,22],[14,15],8,bind_contact(7243,[38,21],[38,22],8)),
      from_center:bind_edge([14,15],[38,22],2,bind_contact(7244,[14,16],[14,15],2)),
      to_route2:bind_edge([54,5],[8,40],6,bind_contact(7251,[55,5],[54,5],6)),
      from_route2:bind_edge([8,40],[54,5],2,bind_contact(7252,[8,41],[8,40],2)),
      to_magnolia:bind_edge([42,12],[11,16],8,bind_contact(7253,[42,11],[42,12],8)),
      from_magnolia:bind_edge([11,16],[42,12],2,bind_contact(7254,[11,17],[11,16],2))}
    actors={sonia:bind_contact(7281,[15,8],[15,9],8),hop:bind_contact(7282,[14,10],[14,11],8)}
    @verified={}
    @event_info={town:{7241=>[45,35,"GALAR_G01I_TO_LAB",""],7243=>[38,21,"GALAR_G01I_TO_CENTER",""],
                       7251=>[55,5,"GALAR_G01I_TO_ROUTE2",""],
                       BlueGalarG01R::STATION[:id]=>[*BlueGalarG01R::STATION[:xy],
                         BlueGalarApprovedOpening::ACTOR_NAMES.fetch(:meeting),BlueGalarG01R::LEON]},
                 lab:{7242=>[14,17,"GALAR_G01I_FROM_LAB",""],
                      7281=>[15,8,"GALAR_G01I_SONIA","trainer_BLUE_GALAR_SONIA_QA"]},
                 center:{7244=>[14,16,"GALAR_G01I_FROM_CENTER",""],7282=>[14,10,"GALAR_G01I_HOP_CENTER","trainer_BLUE_GALAR_HOP_QA"]},
                 r02:{7252=>[8,41,"GALAR_G01I_FROM_ROUTE2",""],7253=>[42,11,"GALAR_G01I_TO_MAGNOLIA",""]},
                 magnolia:{7254=>[11,17,"GALAR_G01I_FROM_MAGNOLIA",""]}}
    (@maps.keys-[:r01,:town,:lab]).each do |role|
      cfg=@maps.fetch(role)
      @verified[role]=tree(Marshal.load(blob("Data/Map#{cfg.fetch(:id)}.rxdata",cfg.fetch(:sha256))))
    end
    town=File.binread("Data/Map7001.rxdata")
    @verified[:town]=tree(Marshal.load(town))
    raise "G02 native merged town changed after inherited compiler" unless
      @seeded_station && @verified[:town]==@seeded_station
    @town_runtime_sha=BlueGalarG01Y.sha256(town)
    @verified[:lab]=tree(Marshal.load(blob("Data/Map7024.rxdata",m3)))
    original=pbLoadRegionalDexes
    owner,dex=$player,$player.pokedex
    verdict=BlueGalarSoniaDexSaveGuard.align!(owner,dex,original,
      legacy_digest:stock,ordered_digest:region,
      attest_previous:proc do |player,d,sha|
        d.equal?($player.pokedex) && player.equal?($player) && player.save_slot=="File A" &&
          sha==stock && BlueGalarG01W.writes.empty? &&
          BlueGalarG01Y.sha256(File.binread(File.join(profile,"saves","File A.rxdata")))==save
      end)
    raise "G02 legacy disposable Dex could not be aligned (#{verdict})" unless
      verdict==:aligned_locked && !dex.unlocked?(35) && dex.dexes_count==37
    dex_attestation=proc do |role,n,sha|
      role==:galar && n==35 && sha==region &&
       BlueGalarSoniaDexSaveGuard.catalog?(pbLoadRegionalDexes,stock,sha)
    end
    c=BlueGalarWedgehurstChapter.configure!(seal,
      maps:@maps,transitions:transitions,actors:actors,dex_index:35,
      dex_sha256:region,scope: :through_magnolia_v1,
      attest_map:method(:attest).to_proc,attest_dex:dex_attestation,
      read_weald:proc{|meta|BlueGalarRoute01PostWealdSourceGate.weald_after_mom(meta)})
    raise "G02 could not mount scoped stock door witness" unless BlueGalarWedgehurstChapter.install_native_door_observer!
    EventHandlers.add(:on_leave_map,:g02_native_opening_seam,proc do |id,map|
      key=case [$game_map.map_id,id]
      when [7011,7001] then :from_route1
      when [7001,7011] then :back_route1
      end
      c.depart!(key,map) if key
    end)
    EventHandlers.add(:on_enter_map,:g02_native_opening_seam,proc do |old_id|
      c.arrived!(old_id) if [[7011,7001],[7001,7011]].include?([old_id,$game_map.map_id])
    end)
    [c,dex]
  end
end

module BlueGalarG02Choice
  class << self
    attr_accessor :key,:since,:used
  end
  module Tap
    def trigger?(key,*args)
      q=BlueGalarG02Choice
      if q.key && caller_locations(1,7).any?{|l|l.base_label=="pbShowCommands"}
        if key==q.key && !q.used && System.uptime-q.since>0.35
          q.used=true
          return true
        end
        return false if [Input::USE,Input::BACK].include?(key)
      end
      super
    end
  end
end

module BlueGalarG01LWindows
  def self.g02_center_choice(key)
    q=BlueGalarG02Choice
    q.key=key
    q.since=System.uptime
    q.used=false
    g02_native_action(7282,[7098,14,11],8,[7098,14,11])
    need(q.used,"G02 stock Center menu never received a real choice key")
  ensure
    q.key=nil
  end

  def self.g02_local_path(target)
    map=$game_map
    start=pos.values_at(1,2)
    queue=[start]
    pre={start=>nil}
    blocked=map.events.values.reject{|e|e.through || e.character_name.empty?}.map{|e|[e.x,e.y]}
    until queue.empty? || pre.key?(target)
      x,y=at=queue.shift
      VECS.each do |dir,(dx,dy,reverse)|
        nx,ny=cell=[x+dx,y+dy]
        next if pre.key?(cell) || blocked.include?(cell) || !map.valid?(nx,ny)
        next unless map.passable?(x,y,dir,$game_player) && map.passable?(nx,ny,reverse,$game_player)
        pre[cell]=[at,dir]
        queue<<cell
      end
    end
    return unless pre.key?(target)
    path=[]
    cell=target
    while pre[cell]
      cell,dir=pre.fetch(cell)
      path<<dir
    end
    path.reverse
  end

  def self.g02_walk(x,y)
    path=g02_local_path([x,y])

    need(path,"G02 no native foot path to #{[x,y]}")
    path.each{|dir|drive(dir)}
  end

  def self.g02_center_and_magnolia(c)
    Input.singleton_class.prepend(BlueGalarG02Choice::Tap)
    g02_walk(54,5)
    g02_native_action(7251,[7001,54,5],6,[7001,54,5])
    need(!c.route2_ready?,"G02 Route 2 opened before Hop")
    g02_walk(38,22)
    g02_native_action(7243,[7001,38,22],8,[7098,14,15])
    need(c.stage==:entered_center && native_colors>4,"G02 actual Center did not open")
    g02_native_action(7244,[7098,14,15],2,[7001,38,22])
    need(c.stage==:entered_center && !c.route2_ready?,"G02 Center exit bypassed the required Hop choice")
    g02_native_action(7243,[7001,38,22],8,[7098,14,15])
    g02_walk(14,11)
    g02_center_choice(Input::BACK)
    need(c.stage==:entered_center && !c.route2_ready?,"G02 cancelled dialogue was credited")
    g02_center_choice(Input::USE)
    need(c.stage==:hop_resolved && !c.route2_ready?,"G02 completed choice not received or released Route 2 too soon")
    BlueGalarG01W.progress("g02-native-Hop-choice-cancel-denied-and-explicit-use-accepted")
    g02_walk(14,15)
    g02_native_action(7244,[7098,14,15],2,[7001,38,22])
    need(c.stage==:exited_center && c.route2_ready?,"G02 stock Center departure failed to unlock R02")
    g02_walk(54,5)
    g02_native_action(7251,[7001,54,5],6,[7012,8,40])
    need(c.stage==:entered_route2 && native_colors>4 && $game_player.direction==8,"G02 R02 native arrival incorrect")
    path=g02_local_path([42,12])
    need(path && path.length==62,"G02 actual R02 collision path differs")
    path.each{|dir|drive(dir)}
    g02_native_action(7253,[7012,42,12],8,[7025,11,16])
    need(c.stage==:arrived_magnolia && native_colors>4,"G02 native Magnolia did not render or receive entry")
    g02_native_action(7254,[7025,11,16],2,[7012,42,12])
    g02_walk(8,40)
    g02_native_action(7252,[7012,8,40],2,[7001,54,5])
    need($game_player.direction==4 && c.stage==:arrived_magnolia && c.route2_ready?,"G02 native R02 return incorrect")
    BlueGalarG01W.progress("g02-native-six-contacts-returned-to-Wedgehurst")
  end

  def self.g02_native_action(event_id,stand,face,want)
    e=$game_map.events.fetch(event_id)
    need(pos==stand && idle? && e.trigger==0,"G02 wrong native Action approach #{event_id}")
    $game_player.turn_generic(face)
    need($game_player.check_event_trigger_there([0]) && e.starting,"G02 Action did not select event #{event_id}")
    i=pbMapInterpreter
    i.setup_starting_event
    need(i.running? && i.get_self.equal?(e),"G02 interpreter was not the actual event #{event_id}")
    u=BlueGalarG01U
    u.dialogue=true
    u.closed=0
    stop=System.uptime+17
    while i.running?
      Graphics.update
      Input.update
      i.update
      $scene.transfer_player if $game_temp.player_transferring
      need(System.uptime<stop,"G02 native event never returned")
    end
    $scene.updateMaps
    $scene.updateSpritesets
    Graphics.update
    need(pos==want && idle?,"G02 native Action landed at #{pos}, expected #{want}")
  ensure
    u.dialogue=false if u
  end

  def self.g02_sonia_before_center
    w=BlueGalarG01W
    c,dex=BlueGalarG02NativeSonia.setup(@profile)
    owner=$player
    old_flags=(0...37).map{|i|dex.unlocked?(i)}
    had_dex=owner.has_pokedex
    ball_count=$bag.quantity(:POKEBALL)
    r01_pos=pos
    need(c.stage==:awaiting_route1 && c.route1_wooloo_release? == false &&
         old_flags[35]==false,"G02 readiness appeared before Sonia")
    native=BlueGalarRoute01NativePages
    blockers=native::FLOCK.values+native::BINDINGS.values.map{|item|item[:xy]}
    path=g01y_path([17,0],grass:true,blocked:blockers)
    need(path,"G02 no native Route 1 north path")
    path.each{|dir|drive(dir)}
    drive(8,[7001,16,46])
    need(c.stage==:arrived_wedgehurst && native_colors>4,"G02 crossing not authenticated/rendered")
    drive(8,[7001,16,45])
    walk(45,36)
    g02_native_action(7241,[7001,45,36],8,[7024,14,16])
    need(c.stage==:entered_lab && native_colors>4 && c.route1_wooloo_release? == false,"G02 premature Sonia grant")
    walk(15,9)
    g02_native_action(7281,[7024,15,9],8,[7024,15,9])
    expected=old_flags.dup
    expected[35]=true
    need(c.stage==:received_dex && c.route1_wooloo_release? && (0...37).map{|i|dex.unlocked?(i)}==expected &&
           owner.equal?($player) && owner.has_pokedex && had_dex!=nil,"G02 Sonia did not give exactly the regional Dex")
    g02_native_action(7281,[7024,15,9],8,[7024,15,9])
    need(c.stage==:received_dex && (0...37).map{|i|dex.unlocked?(i)}==expected,"G02 repeated Sonia changed flags")
    walk(14,16)
    g02_native_action(7242,[7024,14,16],2,[7001,45,36])
    need(c.stage==:exited_lab && !c.route2_ready? && c.hop_center!(nil)==:wrong_scene,"G02 released a later gate")
    w.deadline=System.uptime+240
    g02_center_and_magnolia(c)
    g02_walk(16,46)
    drive(2,[7011,17,0])
    need(BlueGalarRoute01PostWealdSourceGate.wooloo_state($PokemonGlobal)==:released &&
         native::FLOCK.keys.all? {|n| e=$game_map.events[n]
           e && e.through && e.character_name.empty? && !$game_self_switches[[7011,n,"A"]]},
         "G02 native Sonia grant did not clear the three actual Wooloo pages")
    drive(2,[7011,17,1])
    shortcut=g01y_path([14,24],grass:false,blocked:[])
    need(shortcut && shortcut.size==26,"G02 native release did not reopen the original dry route")
    shortcut.each{|dir|drive(dir)}
    path=g01y_path(r01_pos[1,2],grass:true,blocked:[])
    need(path,"G02 no native return from Wedgehurst")
    path.each{|dir|drive(dir)}
    need(pos==r01_pos && owner.equal?($player) && w.writes.empty? && $bag.quantity(:POKEBALL)==ball_count,
       "G02 cold witness moved saved bytes, owner or inventory")
    @g02_sonia_native=true
    BlueGalarG01R.checkpoint("g02-native-Wedgehurst-Center-R02-Magnolia-and-return")
  ensure
    EventHandlers.remove(:on_leave_map,:g02_native_opening_seam)
    EventHandlers.remove(:on_enter_map,:g02_native_opening_seam)
  end
end
