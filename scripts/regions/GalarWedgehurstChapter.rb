# G01I - Wedgehurst to Magnolia, source-only; no event or map is registered here.
# SWSH reference (story sequence and actual game captures):
# https://bulbapedia.bulbagarden.net/wiki/Appendix:Sword_and_Shield_walkthrough/Section_2
# https://marriland.com/sword-shield/walkthrough/grass-badge/wedgehurst/
# https://pdfteca.com/wp-content/uploads/2024/12/Detonado-Sword-Shield.pdf#page=9
module BlueGalarWedgehurstChapter
  WEALD = "galar.story.initial-weald-return.v1".freeze
  STORE = :@blue_galar_wedgehurst_chapter_v1
  # Signed later over the complete post-assembly binding bundle. Empty on purpose.
  REVISIONS = {}.freeze
  REVERSE_DOOR={to_lab: :from_lab,from_lab: :to_lab,
    to_center: :from_center,from_center: :to_center,
    to_route2: :from_route2,from_route2: :to_route2,
    to_magnolia: :from_magnolia,from_magnolia: :to_magnolia}.freeze
  REVERSE_FACE={2=>8,4=>6,6=>4,8=>2}.freeze
  STATES = %i[awaiting_route1 arrived_wedgehurst entered_lab received_dex exited_lab
              entered_center hop_resolved exited_center entered_route2 arrived_magnolia].freeze
  IDS = {r01:7011,town:7001,lab:7024,r02:7012,magnolia:7025}.freeze
  # Different border normals (Wedgehurst east, Route 2 south); not a continuous
  # opposite-edge connection. The actual two landing/transition events are pending.
  ROUTE2_SEALED_VISUAL_CAPS = {town:[55,5].freeze,r02:[8,41].freeze}.freeze
  DIRS = {2=>[0,1].freeze,4=>[-1,0].freeze,6=>[1,0].freeze,8=>[0,-1].freeze}.freeze
  # [source role, destination role, minimum prior state, optional first increment, event kind]
  TRANSITIONS = {
    from_route1:  [:r01,:town,0,1,:border].freeze,
    back_route1:  [:town,:r01,1,nil,:border].freeze,
    to_lab:       [:town,:lab,1,2,:door].freeze,
    from_lab:     [:lab,:town,2,4,:door].freeze,
    to_center:    [:town,:center,4,5,:door].freeze,
    from_center:  [:center,:town,5,7,:door].freeze,
    to_route2:    [:town,:r02,7,8,:threshold].freeze,
    from_route2:  [:r02,:town,8,nil,:threshold].freeze,
    to_magnolia:  [:r02,:magnolia,8,9,:door].freeze,
    from_magnolia:[:magnolia,:r02,9,nil,:door].freeze
  }.freeze
  ACTORS = {sonia: [:lab,"GALAR_G01I_SONIA".freeze].freeze, hop: [:center,"GALAR_G01I_HOP_CENTER".freeze].freeze}.freeze
  # Need real MapID, stable native pages, tested map SHA/role, certified safe arrival
  # cells, verified local regionaldex index and proper Weald completion emitter.
  def self.build_contract!(manifest_sha256, **options)
    raise ArgumentError, "no compiled revision enabled" unless REVISIONS.key?(manifest_sha256)
    value = Contract.new(**options)
    raise ArgumentError, "binding disagrees with approved manifest" unless value.digest == manifest_sha256
    value
  end
  private_class_method :build_contract!

  def self.configure!(manifest_sha256, **options)
    raise ArgumentError, "already configured" if @contract || @preview_attempted
    @contract = build_contract!(manifest_sha256, **options)
  end

  # Engine bootstrap only, not a title-menu query and not a save initializer.
  # A partially installed observer is inert because active remains nil. The
  # encounter registrar must use its supplied gate before enabling producers.
  def self.attach_prepared_preview!(manifest_sha256, outer_ready: -> { true }, **options)
    return false if @contract || @preview_attempted || !block_given? || !outer_ready.is_a?(Proc)
    candidate = build_contract!(manifest_sha256, **options)
    @preview_attempted = true
    @preview_pending = candidate
    return false unless install_native_observers!
    armed = -> { active.equal?(candidate) && native_observers_installed? }
    return false unless yield(candidate,armed)==true
    @ready_scope = outer_ready
    @contract = candidate
    true
  ensure
    @preview_pending = nil if candidate && @preview_pending.equal?(candidate)
  end

  def self.active
    @contract if !@ready_scope || @ready_scope.call==true
  rescue StandardError
    nil
  end

  module NativeDoorScene
    def transfer_player(*args,&block)
      contract=BlueGalarWedgehurstChapter.active
      temp=$game_temp
      frame=nil
      if contract && temp && temp.player_transferring
        frame=contract.enter_native_door_frame!(
          [temp.player_new_map_id,temp.player_new_x,temp.player_new_y,temp.player_new_direction],self,$map_factory)
      end
      begin
        result=super
        contract.finish_native_door_frame!(frame,self,$map_factory) if frame
        result
      ensure
        contract.cancel_native_door_frame!(frame) if frame
      end
    end
  end

  # Only command transfers and real map-factory edge changes can credit arrivals.
  module NativeBorderFactory
    def setCurrentMap(*args,&block)
      chapter=BlueGalarWedgehurstChapter.active
      frame=chapter&.enter_native_border_frame!(self)
      result=super
      chapter.finish_native_border_frame!(frame,self) if frame
      result
    ensure
      chapter.cancel_native_border_frame!(frame) if frame
    end
  end

  def self.install_native_observers!
    return false unless (@contract || @preview_pending) && defined?(Scene_Map) && defined?(PokemonMapFactory) && defined?(EventHandlers) &&
      Scene_Map.method_defined?(:transfer_player) && PokemonMapFactory.method_defined?(:setCurrentMap)
    return true if @native_observers
    Scene_Map.prepend(NativeDoorScene)
    PokemonMapFactory.prepend(NativeBorderFactory)
    EventHandlers.add(:on_leave_map,:blue_galar_wedgehurst_signed_transfer,proc do |id,map|
      if map && map.map_id==0
        active&.observe_uninitialized_door_map!(id,map,$scene,$map_factory)
      elsif map
        active&.observe_stock_border_target!(id,map,$map_factory)
      end
    end)
    @native_observers=true
  end

  def self.native_observers_installed?
    @native_observers==true
  end

  class Contract
    def initialize(maps:, transitions:, actors:, dex_index:, dex_sha256:, attest_map:, attest_dex:, read_weald:)
      raise ArgumentError, "map role keys" unless keys?(maps,:r01,:town,:lab,:r02,:magnolia,:center)
      @maps = maps.transform_values do |m|
        raise ArgumentError, "map revision/type" unless keys?(m,:id,:size,:sha256) &&
          m[:id].is_a?(Integer) && m[:id].between?(7000,7999) &&
          pair?(m[:size]) && m[:size].all? { |v| v.between?(3,256) } &&
          m[:sha256].is_a?(String) && m[:sha256].match?(/\A[0-9a-f]{64}\z/)
        {id:m[:id],size:m[:size].dup.freeze,sha256:m[:sha256].dup.freeze}.freeze
      end.freeze
      raise ArgumentError, "map role allocation" unless IDS.all? { |k,v| @maps[k][:id] == v } &&
        @maps.values.map { |m| m[:id] }.uniq.size == @maps.size
      raise ArgumentError, "missing binding verifiers" unless [attest_map,attest_dex,read_weald].all? { |f| f.is_a?(Proc) } &&
        dex_index.is_a?(Integer) && dex_index >= 0 && dex_sha256.is_a?(String) && dex_sha256.match?(/\A[0-9a-f]{64}\z/)
      @attest_map,@attest_dex,@read_weald,@dex_index,@dex_sha256 = attest_map,attest_dex,read_weald,dex_index,dex_sha256.dup.freeze
      raise ArgumentError, "transition keys" unless keys?(transitions,*TRANSITIONS.keys)
      @edges = transitions.to_h { |key,b| [key,validate_edge(key,b)] }.freeze
      raise ArgumentError, "actor keys" unless keys?(actors,*ACTORS.keys)
      @actors = actors.to_h { |k,v| [k,validate_contact(ACTORS.fetch(k)[0],v)] }.freeze
      validate_manifest!
    end

    def digest
      require "digest"
      require "json"
      Digest::SHA256.hexdigest(JSON.generate([
        @maps.sort.map { |k,r| [k,*r.values_at(:id,:size,:sha256)] },
        @edges.sort.map { |k,r| [k,*r.values_at(:depart,:arrive,:facing,:contact)] },
        @actors.sort.to_a,@dex_index,@dex_sha256
      ]))
    end

    # Not a transport hook; a false result here cannot close G01B's initial dry
    # Route 1 travel. False blocks only progress credit and newly gated gates.
    def route2_ready?
      r = current
      r && r[:step] >= 7 && dex_registered_live?
    end
    # The canonical chapter record already requires the real Weald/Mom
    # witness and same-owner starter. A stock Dex unlock by itself is not Sonia.
    def route1_wild_ready?
      r=current
      !!(r && r[:step]>=3 && dex_registered_live? && verified_map?($game_map,:r01))
    end

    def stage
      r = current
      r && STATES.fetch(r[:step])
    end

    # Observe the exact source object/position immediately before a certified
    # native connection or trusted real local transfer event. No synthetic warp.
    def depart!(key,target,interpreter=nil)
      @pending=nil
      r=current
      return false unless r && @edges.key?(key)
      src,dst,min,_,kind = TRANSITIONS.fetch(key)
      return false if r[:step] < min || (r[:step] >= 3 && !dex_registered_live?)
      b=@edges.fetch(key)
      return false unless verified_map?($game_map,src) && verified_map?(target,dst) &&
        $game_player && [$game_player.x,$game_player.y,$game_player.direction] == b[:depart]+[b[:facing]]
      if kind == :border
        return false unless interpreter.nil?
      else
        return false unless genuine_action?(src,b[:contact],event_name(key),interpreter)
      end
      @pending=[key,r,$player,$PokemonGlobal,$game_map,target].freeze
      true
    end

    def authorize_native_door!(key,interpreter)
      return false unless BlueGalarWedgehurstChapter.native_observers_installed? && REVERSE_DOOR.key?(key) && @edges.key?(key) &&
        !@native_door_frame
      @native_door_intent=nil
      return false unless $scene && $map_factory && $game_temp &&
        !$game_temp.in_battle && !$game_temp.player_transferring &&
        !$game_temp.message_window_showing && !$game_temp.transition_processing
      token=current
      source,dest,min,_,_=TRANSITIONS.fetch(key)
      edge=@edges.fetch(key)
      return false unless token && token[:step]>=min && (token[:step]<3 || dex_registered_live?) &&
        genuine_action?(source,edge[:contact],event_name(key),interpreter)
      # Planned target must be the installed peer attested separately by the
      # scene callback; the exact four stock transfer parameters are locked now.
      reverse=@edges.fetch(REVERSE_DOOR.fetch(key))
      arrival_facing=REVERSE_FACE.fetch(reverse[:facing])
      expected=[@maps.fetch(dest)[:id],*edge[:arrive],arrival_facing].freeze
      @native_door_intent=[key,token,$player,$PokemonGlobal,$game_player,
                           $game_map,$scene,$map_factory,expected].freeze
      true
    end

    def enter_native_door_frame!(request,scene,factory)
      intent,@native_door_intent=@native_door_intent,nil
      return nil if !intent || @native_door_frame || !current_native_door_intent?(intent,scene,factory,true)
      return nil unless request==intent.last && scene.equal?($scene) && factory.equal?($map_factory)
      handle=Object.new.freeze
      @native_door_frame={handle:handle,intent:intent,dest:nil,invalid:false}
      handle
    end

    def observe_uninitialized_door_map!(id,map,scene,factory)
      frame=@native_door_frame
      return false unless frame
      intent=frame.fetch(:intent)
      if frame[:invalid] || frame[:dest] || !current_native_door_intent?(intent,scene,factory,true) ||
         !map || map.equal?($game_map) || map.map_id!=0 || id!=intent.last.first
        frame[:invalid]=true
        return false
      end
      frame[:dest]=map
      true
    end

    def finish_native_door_frame!(handle,scene,factory)
      frame=@native_door_frame
      return false unless handle && frame && handle.equal?(frame[:handle])
      @native_door_frame=nil
      intent=frame.fetch(:intent)
      return false unless !frame[:invalid] && frame[:dest] && frame[:dest].equal?($game_map) &&
        current_native_door_intent?(intent,scene,factory,false)
      key,record,owner,meta,_,source= intent
      @pending=[key,record,owner,meta,source,frame[:dest]].freeze
      arrived!(source.map_id)
    end

    def cancel_native_door_frame!(handle)
      @native_door_frame=nil if @native_door_frame && handle && handle.equal?(@native_door_frame[:handle])
    end

    def enter_native_border_frame!(factory)
      return nil unless BlueGalarWedgehurstChapter.native_observers_installed?&&!@native_border&&
        !@native_door_frame&&$game_map&&$game_player&&factory.equal?($map_factory)&&
        !$game_player.moving?&&!$game_map.valid?($game_player.x,$game_player.y)
      key={7011=>:from_route1,7001=>:back_route1}[$game_map.map_id]
      row=key&&@edges[key]
      return nil unless row&&[$game_player.x,$game_player.y,$game_player.direction]==row[:depart]+[row[:facing]]
      handle=Object.new.freeze
      @native_border={handle:handle,key:key,source:$game_map,factory:factory,target:nil}
      handle
    end

    def observe_stock_border_target!(id,map,factory)
      f=@native_border
      return false unless f&&!f[:target]&&f[:source].equal?($game_map)&&
        f[:factory].equal?(factory)&&factory.equal?($map_factory)&&map.map_id==id
      target_role=TRANSITIONS.fetch(f[:key])[1]
      return false unless id==@maps.fetch(target_role)[:id]&&depart!(f[:key],map)
      f[:target]=map
      f[:pending]=@pending
      true
    end

    def finish_native_border_frame!(handle,factory)
      f=@native_border
      return false unless f&&f[:handle].equal?(handle)&&f[:factory].equal?(factory)&&
        f[:target]&&f[:target].equal?($game_map)&&factory.equal?($map_factory)&&@pending.equal?(f[:pending])
      arrived!(f[:source].map_id)
    end

    def cancel_native_border_frame!(handle)
      f=@native_border
      return false unless f&&f[:handle].equal?(handle)
      @pending=nil if f[:pending]&&@pending.equal?(f[:pending])
      @native_border=nil
      true
    end

    def arrived!(previous_map_id)
      token,@pending=@pending,nil
      return false unless token
      key,r,player,meta,source,dest=token
      src,dst,_,next_step,_=TRANSITIONS.fetch(key)
      return false unless current == r && player.equal?($player) && meta.equal?($PokemonGlobal) &&
        dest.equal?($game_map) && source.map_id == previous_map_id &&
        source.map_id == @maps.fetch(src)[:id] && verified_map?($game_map,dst) &&
        [$game_player.x,$game_player.y] == @edges.fetch(key)[:arrive]
      bump(r,next_step) if next_step && next_step == r[:step]+1 && ![3,6].include?(next_step)
      true
    end

    def sonia!(interpreter)
      r = current
      return :wrong_scene unless r && genuine_action?(:lab,@actors[:sonia],ACTORS[:sonia][1],interpreter)
      return (dex_registered_live? ? :already_registered : :bad_dex) if r[:step] >= 3
      return :not_ready unless r[:step] == 2
      player,dex,meta = $player,$player.pokedex,$PokemonGlobal
      return :bad_dex unless valid_regional_dex?(dex)
      had = player.has_pokedex
      return :bad_dex unless had == true || had == false
      before = dex.dexes_count.times.map { |i| dex.unlocked?(i) }
      begin
        dex.unlock(@dex_index) unless before.fetch(@dex_index)
        player.has_pokedex=true unless had == true
        after = dex.dexes_count.times.map { |i| dex.unlocked?(i) }
        expected = before.dup
        expected[@dex_index]=true
        unless player.equal?($player) && dex.equal?($player.pokedex) && meta.equal?($PokemonGlobal) &&
          current == r && genuine_action?(:lab,@actors[:sonia],ACTORS[:sonia][1],interpreter) &&
          dex_registered_live? && expected == after
          raise "native Dex mutation did not match the certified Galar regional scope"
        end
        bump(r,3,{map:@maps[:lab][:id],source: :sonia,regional_dex:@dex_index}.freeze)
      rescue StandardError
        # The native unlock only changes its own flag. Reject and restore a faulty adapter.
        raise "Dex changed shape during Sonia transaction" unless before.length==dex.dexes_count
        before.each_with_index do |v,i|
          if dex.unlocked?(i) != v
            v ? dex.unlock(i) : dex.lock(i)
          end
        end
        player.has_pokedex=had
        raise
      end
      :registered
    end

    # Give no item, no heal, no capture or endorsement. Acknowledging a real
    # skip is allowed; menu cancellation / scene interruption must not count.
    def hop_center!(interpreter)
      r = current
      return :wrong_scene unless r && genuine_action?(:center,@actors[:hop],ACTORS[:hop][1],interpreter)
      return :already_resolved if r[:step] >= 6
      return :not_ready unless r[:step] == 5 && dex_registered_live? && block_given? && !@intro_busy
      player,meta=$player,$PokemonGlobal
      begin
        @intro_busy=true
        choice=yield
        return :interrupted unless [:explained,:declined].include?(choice) &&
          player.equal?($player) && meta.equal?($PokemonGlobal) && current == r &&
          genuine_action?(:center,@actors[:hop],ACTORS[:hop][1],interpreter)
        bump(r,6,nil,choice)
      ensure
        @intro_busy=false
      end
      :resolved
    end

    private
    def current_native_door_intent?(intent,scene,factory,before_transfer)
      key,record,owner,meta,avatar,source,expected_scene,expected_factory,_=intent
      return false unless current==record && owner.equal?($player) && meta.equal?($PokemonGlobal) &&
        avatar.equal?($game_player) && expected_scene.equal?(scene) && scene.equal?($scene) &&
        expected_factory.equal?(factory) && factory.equal?($map_factory) &&
        (record[:step]<3 || dex_registered_live?)
      return true unless before_transfer
      role=TRANSITIONS.fetch(key)[0]
      edge=@edges.fetch(key)
      source.equal?($game_map) && verified_map?($game_map,role) &&
        [$game_player.x,$game_player.y,$game_player.direction]==edge[:depart]+[edge[:facing]]
    end

    def keys?(h,*keys)
      h.is_a?(Hash) && h.size==keys.size && keys.all? { |k| h.key?(k) }
    end
    def pair?(p)
      p.is_a?(Array) && p.size==2 && p.all? { |v| v.is_a?(Integer) }
    end
    def inside?(role,p)
      size=@maps.fetch(role)[:size]
      pair?(p) && p[0].between?(0,size[0]-1) && p[1].between?(0,size[1]-1)
    end
    def step_xy(xy,dir)
      d=DIRS.fetch(dir)
      [xy[0]+d[0],xy[1]+d[1]]
    end
    def validate_contact(role,c)
      raise ArgumentError, "wrong event binding" unless keys?(c,:id,:xy,:approach,:facing) &&
        c[:id].is_a?(Integer) && c[:id] > 0 && inside?(role,c[:xy]) && inside?(role,c[:approach]) &&
        DIRS.key?(c[:facing]) && step_xy(c[:approach],c[:facing])==c[:xy]
      {id:c[:id],xy:c[:xy].dup.freeze,approach:c[:approach].dup.freeze,facing:c[:facing]}.freeze
    end
    def validate_edge(key,b)
      src,dst,_,_,kind=TRANSITIONS.fetch(key)
      raise ArgumentError, "wrong edge structure" unless keys?(b,:depart,:arrive,:facing,:contact) &&
        DIRS.key?(b[:facing]) && inside?(dst,b[:arrive]) && pair?(b[:depart])
      if kind==:border
        inward={2=>8,4=>6,6=>4,8=>2}.fetch(b[:facing])
        raise ArgumentError, "not a valid outward border step" if b[:contact] ||
          inside?(src,b[:depart]) || !inside?(src,step_xy(b[:depart],inward))
        bind=nil
      else
        bind=validate_contact(src,b[:contact])
        raise ArgumentError, "different transfer event contact" unless [b[:depart],b[:facing]]==bind.values_at(:approach,:facing)
      end
      {depart:b[:depart].dup.freeze,arrive:b[:arrive].dup.freeze,facing:b[:facing],contact:bind}.freeze
    end
    def validate_manifest!
      a,b=@edges.values_at(:from_route1,:back_route1)
      unless a.values_at(:depart,:arrive,:facing)==[[17,-1],[16,46],8] &&
             b.values_at(:depart,:arrive,:facing)==[[16,47],[17,0],2]
        raise ArgumentError, "opening corridor coordinates differ from certified art premise"
      end
      # Reorientation at the Route 2 pairing requires two actual local event contacts.
      {to_route2: :town,from_route2: :r02}.each do |key,role|
        raise ArgumentError, "wrong Route 2 cap" unless @edges[key][:contact][:xy]==ROUTE2_SEALED_VISUAL_CAPS.fetch(role)
      end
      raise ArgumentError, "wrong cardinal approach to reoriented Route 2 transfer" unless
        @edges[:to_route2].values_at(:depart,:facing)==[[54,5],6] &&
        @edges[:from_route2].values_at(:depart,:facing)==[[8,40],2]
      @edges[:to_route2][:arrive].tap do |p|
        raise ArgumentError, "unsafe R02 return arrival" unless p == @edges[:from_route2][:depart]
      end
      @edges[:from_route2][:arrive].tap do |p|
        raise ArgumentError, "unsafe town return arrival" unless p == @edges[:to_route2][:depart]
      end
      [[:to_lab,:from_lab],[:to_center,:from_center],[:to_magnolia,:from_magnolia]].each do |left,right|
        a,b=@edges.values_at(left,right)
        raise ArgumentError, "door return does not use the paired approach" unless
          a[:arrive]==b[:depart] && b[:arrive]==a[:depart]
      end
      uses=@actors.map { |k,r| [ACTORS[k][0],r[:id]] }
      uses+=@edges.filter_map { |k,r| [TRANSITIONS[k][0],r[:contact][:id]] if r[:contact] }
      raise ArgumentError, "reused actor or door on map" unless uses.uniq.size==uses.size
    end
    def event_name(key)
      "GALAR_G01I_#{key.to_s.upcase}"
    end
    def verified_map?(map,role)
      p=@maps.fetch(role)
      map && map.map_id==p[:id] && [map.width,map.height]==p[:size] &&
        @attest_map.call(map,role,p[:sha256])==true
    end
    def genuine_action?(role,b,name,interpreter)
      return false unless interpreter && $game_system && interpreter.equal?($game_system.map_interpreter) &&
        interpreter.running? && verified_map?($game_map,role) && $game_player &&
        [$game_player.x,$game_player.y,$game_player.direction]==b[:approach]+[b[:facing]]
      event=$game_map.events[b[:id]]
      event && event.equal?(interpreter.get_self) && event.map_id==$game_map.map_id &&
        event.name==name && event.trigger==0 && [event.x,event.y]==b[:xy] &&
        event.list.is_a?(Array) && interpreter.instance_variable_get(:@list).equal?(event.list)
    end
    def valid_regional_dex?(dex)
      dex && dex.dexes_count.is_a?(Integer) && @dex_index < dex.dexes_count-1 &&
        @attest_dex.call(:galar,@dex_index,@dex_sha256)==true
    end
    def dex_registered_live?
      $player && $player.has_pokedex == true && valid_regional_dex?($player.pokedex) &&
        $player.pokedex.unlocked?(@dex_index)
    end
    def current
      return nil unless $player && $PokemonGlobal && defined?(BlueGalarApprovedOpening) &&
        BlueGalarApprovedOpening.phase == :granted
      starter=BlueGalarApprovedOpening.starter_receipt
      return nil unless starter && starter[:owner_id].eql?($player.id)
      milestone=@read_weald.call($PokemonGlobal)
      return nil unless keys?(milestone,:schema,:milestone,:owner_id,:starter_personal_id) &&
        milestone[:schema].eql?(1) && milestone[:milestone]==WEALD && milestone[:owner_id].eql?($player.id) &&
        milestone[:starter_personal_id].eql?(starter[:personal_id])
      defaults={schema:1,owner_id:$player.id,starter_personal_id:starter[:personal_id],step:0,dex:nil,center:nil}
      return defaults unless $PokemonGlobal.instance_variable_defined?(STORE)
      s=$PokemonGlobal.instance_variable_get(STORE)
      return nil unless keys?(s,*defaults.keys) && [:schema,:owner_id,:starter_personal_id].all? { |k| s[k].eql?(defaults[k]) } &&
        s[:step].is_a?(Integer) && s[:step].between?(1,STATES.size-1)
      dex={map:@maps[:lab][:id], source: :sonia, regional_dex:@dex_index}
      return nil unless s[:dex].eql?(s[:step] >= 3 ? dex : nil) &&
        (s[:step] >= 6 ? [:explained,:declined].include?(s[:center]) : s[:center].nil?)
      s
    end
    def bump(s,step,dex=nil,center=nil)
      raise "non-consecutive chapter update" unless step == s[:step]+1
      $PokemonGlobal.instance_variable_set(STORE,s.merge(step:step,dex:dex||s[:dex],center:center||s[:center]).freeze)
    end
  end
  private_constant :Contract
end
