# encoding: UTF-8
# Paldea exterior routes: reuse the exact native gate IDs, destinations, and story conditions.
module MapIDPaldeaConnections
  # Additional *parallel* entrance lanes of already-authored urban gates.
  # The clean atlas pages 6,7,10,12,13,35,36,37 show these widths.
  # Never open collision cells: a lane is admitted only when BOTH existing native tiles are dry and clear.
  LANE_OFFSETS = {
    [8004,110]=>[-1,1], [8005,115]=>[-1,1], [8005,116]=>[-1,1],
    [8008,119]=>[-1,1], [8008,120]=>[-1,1], [8010,129]=>[-1,1],
    [8011,137]=>[-1,1], [8038,121]=>[-1,1], [8039,133]=>[1],
    [8040,138]=>[-1,1], [8040,135]=>[-1,1]
  }.freeze
  # New seams only after matching authentic geography, clean atlas road ends, and native effective geometry.
  # [source,eid,width,height,x,y,sx,sy,dest,dx,dy,arrival_direction]
  NEW_SEAMS = [
    [8006,29001,105,74,27,0,27,1,8020,15,62,8].freeze,
    [8020,29002,85,68,15,63,15,62,8006,27,1,2].freeze,
    [8023,29003,139,57,69,7,69,8,8025,53,41,4].freeze,
    [8025,29004,72,49,54,41,53,41,8023,69,8,2].freeze,
    [8003,29005,110,50,23,49,23,48,8013,10,25,6].freeze,
    [8013,29006,69,52,9,25,10,25,8003,23,48,8].freeze
  ].freeze
  MAP_PINS={
    "Data/blue-paldea-opening/Map8006.rxdata"=>"83cb7a3bca5583b9d604db97ed02015f68380b010c2759cdac76c4ada415c7e4",
    "Data/blue-paldea-campaign-android/Map8020.rxdata"=>"02ec9c598faab1b1149162498f123f04b3620f5cddd0979db3621fdeff507a3d",
    "Data/blue-paldea-campaign-android/Map8023.rxdata"=>"2a9100ba2860c106d3d08efb5d119d35ccef9db4f05aafd2af5c7a409f88c5f7",
    "Data/blue-paldea-campaign-android/Map8025.rxdata"=>"7c5f011361e1a6d1b0c2d1d6fec28e710110d6ab3285677c29acd08395e3ab1b",
    "Data/blue-paldea-opening/Map8003.rxdata"=>"260f5fd084a4bcbc79984ff45af2a466f9cfad198e9b2b4dc4622dc5e4806748",
    "Data/blue-paldea-opening/Map8013.rxdata"=>"38cd8c5f0c66a03da707162e747d1bb219ef61a88ee15a413ea3328b52d512d0"
  }.freeze
  def self.installed?; @installed==true; end
  def self.added_keys; @added_keys || []; end
  def self.seam(mid,eid)
    NEW_SEAMS.find{|r|r[0,2]==[mid,eid]}
  end
  def self.approved?(mid)
    (defined?(PaldeaIntegrated) && PaldeaIntegrated.approved?(mid)) ||
      (defined?(BluePocoPaldeaNative) && BluePocoPaldeaNative.active?(mid)) ||
      (defined?(PaldeaL5ExpansionQA) && PaldeaL5ExpansionQA.active?(mid))
  rescue StandardError,ScriptError
    false
  end
  def self.dry_floor?(live,x,y)
    raw=live.instance_variable_get(:@map)
    return false unless raw.is_a?(RPG::Map) && live.valid?(x,y)
    [0,1,2].map{|z|raw.data[x,y,z]}==[385,0,0] &&
      (live.passages[385]&15)==0 && live.terrain_tags[385]==0
  rescue StandardError,ScriptError
    false
  end
  def self.free?(live,x,y,except=nil)
    raw=live.instance_variable_get(:@map)
    raw && raw.events.values.none?{|ev|ev.id!=except && [ev.x,ev.y]==[x,y]} &&
      live.events.values.none?{|ev|ev.id!=except && [ev.x,ev.y]==[x,y]}
  rescue StandardError,ScriptError
    false
  end
  def self.lane_for(live,row,key,x,y,dir)
    delta=MapIDPaldeaEventFixes::DIRECTIONS[dir]
    return nil unless delta && [row[0]-row[2],row[1]-row[3]]==delta
    (LANE_OFFSETS[key]||[]).each do |offset|
      a,b=delta[0]==0 ? [offset,0] : [0,offset]
      sx,sy=row[2]+a,row[3]+b
      tx,ty=row[0]+a,row[1]+b
      next unless [x,y]==[sx,sy]
      next unless [[sx,sy],[tx,ty]].all?{|u,v|dry_floor?(live,u,v) && free?(live,u,v)}
      return [tx,ty,sx,sy].freeze
    end
    nil
  end
  def self.seam_name(row); "Paldea mapa conectado #{row[0]} > #{row[8]}"; end
  def self.seam_script; "MapIDPaldeaConnections.cross?(@event_id,get_character(0))"; end
  def self.seam_row(row)
    [*row[4,8],:seam,seam_name(row),seam_script,nil].freeze
  end
  def self.event_for(row)
    mid,eid,w,h,x,y,sx,sy,dest,dx,dy,dir=row
    event=RPG::Event.new(x,y)
    event.id=eid; event.name=seam_name(row)
    page=event.pages.fetch(0)
    page.trigger=0; page.through=true
    page.list=[RPG::EventCommand.new(111,0,[12,seam_script]),
      RPG::EventCommand.new(201,1,[0,dest,dx,dy,dir,0]),
      RPG::EventCommand.new(0,1,[]),RPG::EventCommand.new(412,0,[]),RPG::EventCommand.new(0,0,[])]
    event
  end
  def self.mount_new!(live)
    return true unless installed? && live && NEW_SEAMS.any?{|r|r[0]==live.map_id}
    raw=live.instance_variable_get(:@map)
    return false unless raw.is_a?(RPG::Map) && approved?(live.map_id)
    NEW_SEAMS.select{|r|r[0]==live.map_id}.each do |r|
      eid,w,h,x,y,sx,sy,dest=r[1,8]
      next unless [raw.width,raw.height]==[w,h] && approved?(dest)
      next unless [[x,y],[sx,sy]].all?{|u,v|dry_floor?(live,u,v) && free?(live,u,v,eid)}
      if raw.events.key?(eid) || live.events.key?(eid)
        old=raw.events[eid]; native=live.events[eid]
        next unless old && native && old.name==seam_name(r) && [old.x,old.y]==[x,y] &&
          native.name==seam_name(r) && [native.x,native.y]==[x,y]
        next
      end
      e=event_for(r)
      raw.events[eid]=e
      begin
        native=Game_Event.new(live.map_id,e,live)
        raise "New seam identity" unless native.id==eid && native.name==e.name && [native.x,native.y]==[x,y]
        live.events[eid]=native
      rescue StandardError,ScriptError
        raw.events.delete(eid) if raw.events[eid].equal?(e) && !live.events.key?(eid)
        raise
      end
    end
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("PALDEA_CONNECTION_MOUNT_REFUSED",e)
    false
  end
  def self.cross?(eid,event)
    return false unless installed? && $game_map && $PokemonGlobal && event
    native=seam($game_map.map_id,eid)
    return false unless native && approved?(native[8]) &&
      $game_map.events[eid].equal?(event) && event.name==seam_name(native)
    row=MapIDPaldeaEventFixes.step_row(event)
    return false unless row && row[8]==:seam && MapIDPaldeaEventFixes.consume(event,row)
    return true if PaldeaTreasureHunt.briefed?($PokemonGlobal)
    pbMessage("Antes de seguir, participe da abertura da Caça ao Tesouro na Academia.")
    false
  end
  module CacheMount
    def load_map(*a,**kw,&b)
      result=super
      if $map_factory && $map_factory.respond_to?(:maps)
        $map_factory.maps.each{|map|MapIDPaldeaConnections.mount_new!(map)}
      end
      result
    end
  end
  module MapMount
    def setup(*a,**kw,&b)
      result=super
      MapIDPaldeaConnections.mount_new!(self)
      result
    end
  end
  module NativeFixExtension
    def native_row?(key,row)
      if row[8]==:seam
        seam=MapIDPaldeaConnections.seam(*key)
        return !!(seam && row==MapIDPaldeaConnections.seam_row(seam))
      end
      super
    end
    def walk_before(hero,dir)
      native=super
      return native if native
      return nil unless live_context?(hero) && !hero.moving? && !hero.jumping? &&
        !pbMapInterpreterRunning? && MapIDPaldeaEventFixes::DIRECTIONS[dir]
      live=$game_map
      MapIDPaldeaConnections::LANE_OFFSETS.each_key do |key|
        next unless key[0]==live.map_id
        ev=live.events[key[1]]
        row=ev && step_row(ev)
        next unless row && row[8]==:integrated
        lane=MapIDPaldeaConnections.lane_for(live,row,key,hero.x,hero.y,dir)
        return [hero,live,ev,row,dir,lane].freeze if lane
      end
      nil
    end
    def walk_after(ticket)
      return super unless ticket && ticket.length==6
      hero,live,ev,row,dir,lane=ticket
      return unless live_context?(hero) && live.equal?($game_map) &&
        live.events[ev.id].equal?(ev) && hero.direction==dir &&
        [hero.x,hero.y]==lane[0,2] && !hero.jumping? && step_row(ev).equal?(row)
      @walk=ticket
    end
    def finish(hero)
      ticket=@walk
      return super unless ticket && ticket.length==6
      h,live,ev,row,dir,lane=ticket
      valid=h.equal?(hero) && live_context?(hero) && !hero.moving? && !hero.jumping? &&
        hero.instance_variable_get(:@moved_this_frame) && live.equal?($game_map) &&
        [hero.x,hero.y]==lane[0,2] && hero.direction==dir &&
        !pbMapInterpreterRunning? && live.events[ev.id].equal?(ev) && step_row(ev).equal?(row) &&
        MapIDPaldeaConnections.free?(live,*lane[0,2])
      if valid
        @dispatch=ticket; @walk=nil
        begin
          ev.start
          yield
        ensure
          @dispatch=nil
        end
      else
        @walk=nil unless hero.moving?
        yield
      end
    end
    def can_dispatch?(ev,row)
      ticket=@dispatch
      return super unless ticket && ticket.length==6
      h,live,e,r,dir,lane=ticket
      e.equal?(ev) && r.equal?(row) && h.equal?($game_player) &&
        live.equal?($game_map) && live.events[ev.id].equal?(ev) &&
        [$game_player.x,$game_player.y]==lane[0,2] && $game_player.direction==dir
    end
    def consume(ev,row)
      ticket=@armed
      return super unless ticket && ticket.length==6
      h,live,e,r,dir,lane=ticket
      @armed=nil if e.equal?(ev)
      return false unless e.equal?(ev) && r.equal?(row) && h.equal?($game_player) &&
        live.equal?($game_map) && live.events[ev.id].equal?(ev) &&
        [h.x,h.y]==lane[0,2] && h.direction==dir && step_row(ev).equal?(row)
      i=pbMapInterpreter
      i && i.running? && i.instance_variable_get(:@event_id)==ev.id
    end
  end
  def self.install!
    return true if installed?
    f=MapIDPaldeaEventFixes
    return false unless f.installed? && f.pins_match? && MAP_PINS.all?{|path,sha| f.sha256_file(path)==sha}
    old=f::ROWS
    rows=old.dup
    PaldeaIntegrated::GATES.each do |eid,r|
      mid,*coords=r
      next unless (8000..8040).include?(mid) && (8000..8040).include?(coords[4])
      key=[mid,eid].freeze
      rows[key]||=[*coords,:integrated,"Paldea: #{mid} > #{coords[4]}",
        "PaldeaIntegrated.cross?(@event_id,get_character(0))",nil].freeze
    end
    PaldeaL5ExpansionQA::GATES.each do |r|
      mid,eid,*coords=r
      next unless r[12]==:dry && [:none,:treasure_hunt].include?(r[11])
      key=[mid,eid].freeze
      next if PaldeaL5ExpansionQA::PORTAL_ART.key?(key)
      rows[key]||=[*coords[0,8],:l5,PaldeaL5ExpansionQA.gate_nm(mid,eid),
        "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))",nil].freeze
    end
    NEW_SEAMS.each do |r|
      k=r[0,2].freeze
      return false if rows.key?(k) || NEW_SEAMS.count{|a|a[0,2]==k}!=1
      reverse=NEW_SEAMS.find{|a|a[0]==r[8] && a[8]==r[0] &&
        a[6,2]==r[9,2] && a[9,2]==r[6,2]}
      return false unless reverse
      rows[k]=seam_row(r)
    end
    # Existing verified rows are kept byte-equivalent; only exact native gate rows appended.
    f.singleton_class.prepend(NativeFixExtension) unless f.singleton_class.ancestors.include?(NativeFixExtension)
    f.send(:remove_const,:ROWS)
    f.const_set(:ROWS,rows.freeze)
    @added_keys=(rows.keys-old.keys).freeze
    Game_Map.prepend(MapMount) unless NEW_SEAMS.empty? || Game_Map.ancestors.include?(MapMount)
    Game.singleton_class.prepend(CacheMount) unless NEW_SEAMS.empty? || Game.singleton_class.ancestors.include?(CacheMount)
    @installed=true
    if $map_factory && $map_factory.respond_to?(:maps)
      $map_factory.maps.each{|live|mount_new!(live)}
    end
    Paldea02.note("PALDEA_CONNECTIONS_READY additional=#{@added_keys.length} seam_pairs=#{NEW_SEAMS.length/2}")
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("PALDEA_CONNECTIONS_BIND_REFUSED",e)
    false
  end
  module Boot
    def note(message)
      r=super
      MapIDPaldeaConnections.install! if message.to_s.start_with?("PALDEA_FASTBOOT_FINISH")
      r
    end
  end
  def self.install_boot!
    Paldea02.singleton_class.prepend(Boot) unless Paldea02.singleton_class.ancestors.include?(Boot)
  end
end

