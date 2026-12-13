# G01Y isolated engine-only digest/geometry/event witness; never loaded by install.
module BlueGalarG01Y
  extend self
  MID=7011
  ROLE="QA_Galar_Peer_7011".freeze
  BASE="6b1aea56d138cc79dc30d2e4f5e50639ca12bc5fa1f247a45eac01e4c0144e07".freeze
  TILE_BYTES="fdca4ef667c4db9cec85ea57a815d530b3404a1f44a34eee81f451d7c0f3360c".freeze
  MASK=0xffffffff
  K=%w[428a2f98 71374491 b5c0fbcf e9b5dba5 3956c25b 59f111f1 923f82a4 ab1c5ed5
    d807aa98 12835b01 243185be 550c7dc3 72be5d74 80deb1fe 9bdc06a7 c19bf174
    e49b69c1 efbe4786 0fc19dc6 240ca1cc 2de92c6f 4a7484aa 5cb0a9dc 76f988da
    983e5152 a831c66d b00327c8 bf597fc7 c6e00bf3 d5a79147 06ca6351 14292967
    27b70a85 2e1b2138 4d2c6dfc 53380d13 650a7354 766a0abb 81c2c92e 92722c85
    a2bfe8a1 a81a664b c24b8b70 c76c51a3 d192e819 d6990624 f40e3585 106aa070
    19a4c116 1e376c08 2748774c 34b0bcb5 391c0cb3 4ed8aa4a 5b9cca4f 682e6ff3
    748f82ee 78a5636f 84c87814 8cc70208 90befffa a4506ceb bef9a3f7 c67178f2].map{|x|x.to_i(16)}.freeze
  INITIAL=%w[6a09e667 bb67ae85 3c6ef372 a54ff53a 510e527f 9b05688c 1f83d9ab 5be0cd19].map{|x|x.to_i(16)}.freeze

  def rotate(x,n); ((x>>n)|(x<<(32-n)))&MASK; end
  def sha256(raw)
    data=raw.b+"\x80".b
    data<<"\x00".b*((56-data.bytesize%64)%64)
    length=raw.bytesize*8
    data<<[length>>32,length&MASK].pack("N2")
    acc=INITIAL.dup
    data.unpack("N*").each_slice(16) do |buf|
      16.upto(63) do |i|
        x,y=buf[i-15],buf[i-2]
        p=rotate(x,7)^rotate(x,18)^(x>>3)
        q=rotate(y,17)^rotate(y,19)^(y>>10)
        buf[i]=(buf[i-16]+p+buf[i-7]+q)&MASK
      end
      a,b,c,d,e,f,g,h=*acc
      64.times do |i|
        s=rotate(e,6)^rotate(e,11)^rotate(e,25)
        t=(h+s+((e&f)^((~e)&g))+K[i]+buf[i])&MASK
        u=rotate(a,2)^rotate(a,13)^rotate(a,22)
        h,g,f,e,d,c,b,a=g,f,e,(d+t)&MASK,c,b,a,(t+u+((a&b)^(a&c)^(b&c)))&MASK
      end
      acc=acc.zip([a,b,c,d,e,f,g,h]).map{|x,y|(x+y)&MASK}
    end
    acc.map{|x|"%08x"%x}.join
  end
  def ok(v,message); raise message unless v; end
  def hashing_ok
    sha256("")=="e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855" &&
      sha256("abc")=="ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
  end
  def profile
    path=File.realpath(ENV.fetch("BLUE_GALAR_L_PROFILE"))
    ok(File.basename(path).casecmp?("blue-galar-l-profile"),"wrong native QA runner profile")
    path
  end
  def scoped_read(path)
    f=File.realpath(File.join(profile,path))
    ok(File.dirname(f).casecmp?(profile) && File.basename(f)==path && File.file?(f) &&
       !File.symlink?(f),"native route input escaped its QA profile")
    File.binread(f)
  end
  def binding_sha(revision)
    rows=BlueGalarRoute01NativePages::BINDINGS.map do |key,row|
      [key,row[:id],*row[:xy],*row[:approach],row[:direction]].join(",")
    end
    sha256(([MID,revision]+rows).join("\n"))
  end

  def prepare
    ordinal=ENV.fetch("BLUE_GALAR_Y_ROLE_SLOT")
    ok(ordinal.match?(/\A[0-9]{1,5}\z/),"invalid native role ordinal")
    slot=Integer(ordinal)
    ok(slot>2 && hashing_ok && sha256(File.binread("Data/Map7011.rxdata"))==ENV.fetch("BLUE_GALAR_Y_MOUNTED_BASE") &&
       sha256(File.binread("Data/Tilesets.rxdata"))==ENV.fetch("BLUE_GALAR_Y_TILE_CATALOG"),
       "native route base or exact role catalog bytes differ")
    role=load_data("Data/Tilesets.rxdata").fetch(slot)
    stock=load_data("Data/Map7011.rxdata")
    ok(role.tileset_name==ROLE && stock.tileset_id==slot && role.id==slot &&
      BlueGalarRoute01NativePages::ROLE_SHA256==TILE_BYTES,"wrong authored native route role")
    BlueGalarRoute01NativePages.prepare!(stock,role,expected_role_slot:slot,verify_preimage:proc{|raw,g,m,t|
      raw.equal?(stock) && g.equal?(role) && m==BASE && t==TILE_BYTES})
  end
  def seal
    ok(ENV.fetch("BLUE_GALAR_L_MODE")=="route_seal","wrong native compiler scope")
    Game.set_up_system
    load(File.join(profile,"g01y-pickups-plain.rb"))
    product=prepare
    path=File.join(profile,"g01y-Map7011-candidate.rxdata")
    ok(!File.exist?(path),"native route seal already exists")
    roundtrip=File.join(profile,"g01y-Map7011-native-roundtrip.rxdata")
    ok(!File.exist?(roundtrip),"native no-event round trip is not fresh")
    File.binwrite(roundtrip,Marshal.dump(load_data("Data/Map7011.rxdata")))
    raw=Marshal.dump(product)
    File.binwrite(path,raw)
    token=ENV.fetch("BLUE_GALAR_L_NONCE")
    ok(token.match?(/\A[0-9a-f]{24}\z/),"invalid native seal token")
    revision=sha256(raw)
    File.binwrite(File.join(profile,"route_seal.json"),
      "{\"mode\":\"route_seal\",\"nonce\":\"#{token}\",\"native_sha256\":\"#{revision}\","+
      "\"binding_sha\":\"#{binding_sha(revision)}\",\"map\":7011,\"events\":[7261,7262,7263,7264,7265]}\n")
  end
  def mount
    sealed=scoped_read("g01y-Map7011-candidate.rxdata")
    revision=ENV.fetch("BLUE_GALAR_Y_MAP")
    binding=ENV.fetch("BLUE_GALAR_Y_BIND")
    pinned_source=scoped_read("g01y-pickups-pinned.rb")
    ok(sha256(sealed)==revision && sha256(pinned_source)==ENV.fetch("BLUE_GALAR_Y_PICKUP_SRC") &&
       binding_sha(revision)==binding,"independent native and host route seal differ")
    load(File.join(profile,"g01y-pickups-pinned.rb"))
    product=prepare
    ok(Marshal.dump(product)==sealed,"route-cold recompile did not reproduce the independent native seal")
    File.binwrite("Data/Map7011.rxdata",sealed)
    BlueGalarRoute01NativePages.bind!(revision:revision,binding_sha256:binding,verify_mounted:proc{|mid,hash,plane,pages|
      mid==MID && hash==revision && sha256(File.binread("Data/Map7011.rxdata"))==revision &&
      Marshal.dump(product.data)==plane && product.events.transform_values{|e|Marshal.dump(e)}==pages})
    revision
  end
end

module BlueGalarG01LWindows
  def self.g01y_path(target,grass:,blocked:[])
    map=$game_map
    start=pos.values_at(1,2)
    queue=[start]
    pre={start=>nil}
    tiles_on_route=BlueGalarRoute01NativePages::CROP_OCCLUDED+blocked
    until queue.empty? || pre.key?(target)
      x,y=at=queue.shift
      VECS.each do |dir,(dx,dy,reverse)|
        nx,ny=cell=[x+dx,y+dy]
        next if pre.key?(cell) || tiles_on_route.include?(cell) || !map.valid?(nx,ny)
        next if !grass && map.terrain_tag(nx,ny).id==:TallGrass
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
  def self.g01y_early_26
    drive(8,[7011,14,24])
    path=g01y_path([17,1],grass:false)
    need($game_map.events.empty? && path && path.size==26 && g01y_path([17,1],grass:true).size<=26,
         "early physical Route 1 approach is no longer the verified open 26-tile path")
    path.each{|dir|drive(dir)}
    need(pos==[7011,17,1],"native early Route 1 was not traversed")
    drive(8,[7011,17,0])
    BlueGalarG01R.checkpoint("g01y-early-native-dry-26-no-actors")
  end

  def self.g01y_action(id,stand,direction)
    actor=$game_map.events.fetch(id)
    need(pos==[7011,*stand] && idle? && actor.trigger==0 && !actor.over_trigger? &&
         !actor.character_name.empty? && actor.list.map(&:code)==[355,0],
         "wrong native Route 1 Action approach or exact event")
    $game_player.turn_generic(direction)
    need($game_player.check_event_trigger_there([0]) && actor.starting,
         "genuine Route 1 Action did not select the candidate")
    i=pbMapInterpreter
    i.setup_starting_event
    need(i.running? && actor.equal?(i.get_self),"Route 1 engine selected another Action")
    u=BlueGalarG01U
    u.dialogue=true
    u.closed=0
    deadline=System.uptime+12
    while i.running?
      Graphics.update
      Input.update
      i.update
      need(System.uptime<deadline && !$game_temp.player_transferring,"Route 1 Action timed out or transferred")
    end
    $scene.updateMaps
    $scene.updateSpritesets
    Graphics.update
    need(pos==[7011,*stand] && idle?,"native Route 1 pickup Action moved the avatar")
  ensure
    u.dialogue=false if u
  end

  def self.g01y_pause_step_autosave
    w=BlueGalarG01W
    gate=BlueGalarRoute01PostWealdSourceGate
    need(w.phase==:cold && w.root==@saves && SaveData::SAVE_DIR==@saves &&
        w.names.include?("File A.rxdata") && $player.save_slot=="File A" && w.writes.empty? &&
        pos==[7021,24,7] && gate.wooloo_state($PokemonGlobal)==:detour,
        "late stock callback may only be paused in the verified disposable same-owner route phase")
    slot=w.watch_stock
    book=EventHandlers.class_variable_get(:@@events).fetch(:on_player_step_taken)
    slots=book.instance_variable_get(:@callbacks)
    before=w.names.to_h{|name|[name,BlueGalarG01Y.sha256(File.binread(File.join(@saves,name)))]}
    need(EventHandlers.remove(:on_player_step_taken,:auto_save).equal?(slot) && !slots.key?(:auto_save),
         "could not pause only verified disposable stock step callback")
    BlueGalarG01R.checkpoint("g01y-late-disposable-route-stock-step-paused")
    [slot,slots,before]
  end
  def self.g01y_restore_step_autosave(scope)
    return unless scope
    w=BlueGalarG01W
    slot,slots,before=*scope
    need(!slots.key?(:auto_save),"actual step autosave changed during isolated Route 1 probe")
    EventHandlers.add(:on_player_step_taken,:auto_save,slot)
    need(w.watch_stock.equal?(slot) && w.writes.empty? && w.names==before.keys &&
         before.all?{|name,hash| BlueGalarG01Y.sha256(File.binread(File.join(@saves,name)))==hash},
         "late probe changed stock callback or disposable File A bytes")
    BlueGalarG01R.checkpoint("g01y-late-disposable-route-stock-step-restored")
  end

  def self.g01za_boundary(digest,dry)
    m=$game_map
    s=BlueGalarRoute01EncounterScope
    expected=s::COMPONENTS.values.flatten(1).sort
    live=(0...m.width).to_a.product((0...m.height).to_a).select do |x,y|
      t=m.terrain_tag(x,y)
      t && t.id==:TallGrass && t.id_number==10 && t.land_wild_encounters==true
    end
    absent=lambda {s.active.nil? && s::PINS.empty? && GameData::Encounter::DATA.values.none?{|r|r.map==7011}}
    need(expected.uniq.size==42 && live.sort==expected && absent.call,"grass or unsigned registry differs")
    coord=[$game_player.x,$game_player.y]
    need(expected.include?(coord)==!dry,"not on the expected native standing tile")
    auth=lambda do |map,revision|
      map.equal?(m) && revision==digest && BlueGalarG01Y.sha256(File.binread("Data/Map7011.rxdata"))==revision &&
      BlueGalarRoute01NativePages.authentic_runtime?(map)
    end
    calls=[]
    verifier=lambda{|method,edition,species,level,token,ctx|calls<<[method,edition,species,level,token,ctx[:xy]];false}
    kl=s.const_get(:Contract,false)
    gate=kl.new(digest,auth,verifier)
    token=Object.new
    ask=lambda do |contract,method,level|
      result=contract.with_selected(method:method,edition: :sword,species: :SKWOVET,level:level,evidence:token) do
        raise "unsigned token reached the battle body"
      end
      need(result.nil?,"unsigned token yielded a receipt")
    end
    ask.call(gate,:hidden_grass,2)
    ask.call(gate,:visible_grass,6)
    want=dry ? [] : [[:hidden_grass,:sword,:SKWOVET,2,token,coord],[:visible_grass,:sword,:SKWOVET,6,token,coord]]
    need(calls==want,"dry or grass producer boundary differs")
    ask.call(gate,:hidden_grass,6)
    ask.call(gate,:visible_grass,2)
    ask.call(gate,:land,2)
    ask.call(kl.new("0"*64,auth,verifier),:hidden_grass,2)
    need(calls==want && absent.call,"invalid request reached producer or registered encounter")
    @g01za_dry=true if dry
    @g01za_grass=true unless dry
  end

  # This observer is appended only to the isolated Windows QA process.
  # It does not install a hook, populate encounters or consume encounter RNG.
  def self.g01zb_observe(player,map)
    result=[]
    # The stock turn callback is a Proc defined in the Overworld script.
    # Unlike the step call, its implicit receiver is not the player.
    direction_depth=0
    stock_battle=player.method(:pbBattleOnStepTaken)
    battle_path=stock_battle.source_location.first
    tracer=TracePoint.new(:call,:return) do |tp|
      id=tp.method_id
      if id==:trigger && tp.self.equal?(EventHandlers) &&
         tp.binding.local_variable_defined?(:event) &&
         tp.binding.local_variable_get(:event)==:on_player_change_direction &&
         $game_player.equal?(player) && $game_map.equal?(map)
        direction_depth+=tp.event==:call ? 1 : -1
        result << [tp.event,:direction_dispatch,player.x,player.y]
        next
      end
      next unless [:update_event_triggering,:pbOnStepTaken,:pbBattleOnStepTaken].include?(id)
      next unless $game_player.equal?(player) && $game_map.equal?(map)
      authenticated_turn=direction_depth>0 && id==:pbBattleOnStepTaken &&
          tp.path==battle_path && tp.defined_class.equal?(stock_battle.owner)
      next unless tp.self.equal?(player) || authenticated_turn
      result << [tp.event,id,player.x,player.y]
    end
    tracer.enable { yield }
    result
  end

  def self.g01zb_step(dir)
    m=$game_map
    p=$game_player
    ox,oy=p.x,p.y
    dx,dy,_=VECS.fetch(dir)
    nx,ny=ox+dx,oy+dy
    events=g01zb_observe(p,m) { drive(dir) }
    head=[:call,:update_event_triggering,nx,ny]
    tail=[:return,:update_event_triggering,nx,ny]
    step=[:call,:pbOnStepTaken,nx,ny]
    step_end=[:return,:pbOnStepTaken,nx,ny]
    battle=[:call,:pbBattleOnStepTaken,nx,ny]
    opens=events.each_index.select{|i|events[i]==head}
    witness=opens.any? do |i|
      j=((i+1)...events.length).find{|z|events[z]==tail}
      next false unless j
      body=events[(i+1)...j]
      a=body.index(step)
      b=body.index(battle)
      c=body.index(step_end)
      a && b && c && a<b && b<c
    end
    need(pos==[7011,nx,ny] && idle? && witness,
         "native completed grass step did not reach the stock encounter check inside pbOnStepTaken")
    to=VECS.keys.find{|d|d!=p.direction}
    turn=g01zb_observe(p,m){p.turn_generic(to)}
    opened=turn.index([:call,:direction_dispatch,nx,ny])
    checked=turn.index(battle)
    closed=turn.index([:return,:direction_dispatch,nx,ny])
    need(pos==[7011,nx,ny] && p.direction==to &&
         opened && checked && closed && opened<checked && checked<closed &&
         turn.none?{|e|e[0]==:call && e[1]==:pbOnStepTaken},
         "stock direction dispatch did not expose a separate non-step check: #{turn.inspect}")
    @g01zb_step=true
    @g01zb_turn=true
    BlueGalarG01R.checkpoint("g01zb-native-grass-step-and-in-place-turn-distinct")
  end

  # The enhanced battle plug-in wraps the actual command menu.
  # Feed only its pinned stock input callsites, never a battle result.
  module G01ZCBattleSceneScope
    def pbCommandMenuEx(*args)
      return super unless BlueGalarG01V.kind==:route01_hidden_qa
      BlueGalarG01W.progress("g01zc-native-enhanced-command-enter")
      @g01zc_qa_command=true
      $g01zc_native_scene=self
      result=super
      $g01zc_native_commands << result
      BlueGalarG01W.progress("g01zc-native-enhanced-command-result-#{result}")
      result
    ensure
      if @g01zc_qa_command
        @g01zc_qa_command=false
        $g01zc_native_scene=nil if $g01zc_native_scene.equal?(self)
      end
    end
  end

  module G01ZCCommandInput
    def trigger?(key,*args)
      pilot=BlueGalarG01V
      scene=$g01zc_native_scene
      if pilot.kind==:route01_hidden_qa && scene && $game_temp.in_battle
        callsite=caller_locations(1,12).find{|f| f.path.end_with?("[002] Selection Menu.rb") &&
                                                f.path.include?("[DBK] Enhanced Battle UI") &&
                                                (280..290).cover?(f.lineno)}
        if callsite
          cw=scene.instance_variable_get(:@sprites).fetch("commandWindow")
          have=cw.index
          allowed={280=>Input::LEFT,282=>Input::RIGHT,284=>Input::UP,286=>Input::DOWN,290=>Input::USE}
          return false unless allowed[callsite.lineno]==key
          target=have==3 ? Input::USE : ((have & 1)==0 ? Input::RIGHT : Input::DOWN)
          if key==target
            if key==Input::USE
              BlueGalarG01W.progress("g01zc-native-enhanced-run-selected")
            end
            return true
          end
          return false
        end
      end
      super
    end
  end

  # The whole battle is synchronous inside Game_Player#update, after the
  # movement itself has completed. Exclude just the one observed battle frame
  # from the four-second motion budget; keep the stock position/idle checks.
  def self.g01zc_drive_battle_step(dir,pilot,expected_finishes)
    before=pos
    p=$game_player
    dx,dy,_=VECS.fetch(dir)
    dest=[before[0],before[1]+dx,before[2]+dy]
    need(idle? && $game_map.valid?(dest[1],dest[2]) &&
         p.passable?(before[1],before[2],dir),"wild witness step is not a legal native input")
    p.move_generic(dir,true)
    deadline=System.uptime+4
    while p.moving? || p.jumping?
      Graphics.update
      Input.update
      update_start=System.uptime
      finishes_before=pilot.finished
      need(update_start<deadline,"native player motion timed out before encounter")
      p.update
      update_end=System.uptime
      if finishes_before==expected_finishes-1 && pilot.finished==expected_finishes
        deadline+=update_end-update_start
        BlueGalarG01W.progress("g01zc-native-battle-frame-returned")
      end
      need(update_end<deadline,"native player motion timed out outside encounter")
    end
    $scene.updateMaps
    $scene.updateSpritesets
    Graphics.update
    need(pos==dest && idle?,"wild witness did not return to the same native field tile")
    @moves+=1
  end

  # Single native launch witness. The deterministic encounter row exists only
  # inside one verified completed step in this disposable Game.exe process.
  # No production type, spawn rate, map row, or provider is registered.
  def self.g01zc_hidden_qa(digest)
    m=$game_map
    p=$game_player
    owner=$player
    meta=$PokemonGlobal
    e=$PokemonEncounters
    board=GameData::Encounter::DATA
    band=BlueGalarRoute01EncounterScope::COMPONENTS
    origin=[p.x,p.y]
    grass=band.values.find{|cells|cells.include?(origin)}
    dir=VECS.keys.find do |key|
      dx,dy,rev=VECS.fetch(key)
      x,y=origin
      xy=[x+dx,y+dy]
      grass && grass.include?(xy) &&
        m.passable?(x,y,key,p) && m.passable?(*xy,rev,p) &&
        m.events.values.none?{|event|[event.x,event.y]==xy}
    end
    need(dir && m.map_id==7011 && $game_temp && meta.repel==0 &&
         !meta.partner && owner.able_pokemon_count==1 &&
         BlueGalarG01W.phase==:cold && BlueGalarG01W.writes.empty? &&
         BlueGalarRoute01NativePages.authentic_runtime?(m) &&
         BlueGalarG01Y.sha256(File.binread("Data/Map7011.rxdata"))==digest &&
         BlueGalarRoute01PostWealdSourceGate.weald_after_mom(meta) &&
         board.values.none?{|row|row.map==7011} && !e.has_encounter_type?(:Land),
         "unexpected participant, Route 1 terrain, or preexisting encounter row")
    dx,dy,rev=VECS.fetch(dir)
    dest=[origin[0]+dx,origin[1]+dy]
    ticket=sprintf("%s_%d",7011,meta.encounter_version).to_sym
    row=GameData::Encounter.new(id:ticket,map:7011,version:meta.encounter_version,
        step_chances:{Land:255},types:{Land:[[100,:SKWOVET,2,2]]})
    old=e.instance_variables.to_h{|v|[v,e.instance_variable_get(v)]}
    pilot=BlueGalarG01V
    need(pilot.kind.nil? && pilot.records.is_a?(Array),"native battle pilot unavailable")
    Input.singleton_class.prepend(G01ZCCommandInput) unless Input.singleton_class.ancestors.include?(G01ZCCommandInput)
    Battle::Scene.prepend(G01ZCBattleSceneScope) unless Battle::Scene.ancestors.include?(G01ZCBattleSceneScope)
    need(Battle.ancestors.include?(BlueGalarG01V::BattleTap),"native wild observer has not been mounted")
    count,starts,finishes=pilot.records.length,pilot.started,pilot.finished
    party=owner.party.dup
    scaled_level=BlueCampaign.wild_level(party)
    need(BlueCampaign.active? && scaled_level==3,"unexpected Journey wild level for the exact disposable party")
    preballs=$bag.quantity(:POKEBALL)
    mounted=false
    mount_count=0
    restore=lambda do
      if mounted
        need(board[ticket].equal?(row),"temporary encounter row replaced")
        board.delete(ticket)
        (e.instance_variables-old.keys).each{|v|e.remove_instance_variable(v)}
        old.each{|v,val|e.instance_variable_set(v,val)}
        mounted=false
      end
    end
    step_depth=0
    original_choices=[]
    trace=TracePoint.new(:call,:return) do |tp|
      if tp.event==:return && tp.method_id==:choose_wild_pokemon &&
         tp.defined_class==PokemonEncounters && tp.self.equal?(e) && mounted && step_depth==1
        picked=tp.return_value
        original_choices<<(picked.is_a?(Array) ? picked.dup.freeze : picked)
      end
      next unless tp.method_id==:update_event_triggering && tp.self.equal?(p)
      if tp.event==:return
        restore.call if mounted && step_depth==1
        step_depth-=1
        next
      end
      step_depth+=1
      next unless step_depth==1 && mount_count==0 && $game_map.equal?(m) &&
         $player.equal?(owner) && $PokemonGlobal.equal?(meta) && $game_player.equal?(p) &&
         [p.x,p.y]==dest && !p.moving? && !p.jumping? && p.instance_variable_get(:@moved_this_frame)==true
      need(!board.key?(ticket) && m.terrain_tag(*dest).id==:TallGrass &&
           !pbMapInterpreterRunning? && !p.move_route_forcing,
           "Galar wild QA may only arm inside the exact finished grass step")
      board[ticket]=row
      mounted=true
      mount_count+=1
      e.setup(7011)
      need(e.has_encounter_type?(:Land),"native encounter manager rejected the ephemeral table")
      pilot.commands=[]
      pilot.moves=0
      pilot.last_message=0
      pilot.limit=System.uptime+90
      pilot.kind=:route01_hidden_qa
      BlueGalarG01W.progress("g01zc-native-completed-step-row-armed")
    end
    commands=[]
    need($g01zc_native_commands.nil?,"another scoped native command receipt exists")
    $g01zc_native_commands=commands
    begin
      trace.enable { g01zc_drive_battle_step(dir,pilot,finishes+1) }
    ensure
      restore.call
      pilot.kind=nil
      $g01zc_native_commands=nil
    end
    proof=pilot.records[count]
    checks={one_mount:mount_count==1,one_record:pilot.records.length==count+1,
      one_start:pilot.started==starts+1,one_finish:pilot.finished==finishes+1,
      scope:proof && proof[0]==:route01_hidden_qa, stock_selection:original_choices==[[:SKWOVET,2]],
      journey_battle_foe:proof && proof[1]==[:SKWOVET,scaled_level],
      result:proof && proof[2]==3,native_menu_receipt:commands==[3],
      field_tile:pos==[7011,*dest],party:owner.party==party,balls:$bag.quantity(:POKEBALL)==preballs,
      fixture_removed:!board.key?(ticket),manager_restored:!e.has_encounter_type?(:Land)}
    BlueGalarG01W.progress("g01zc-native-battle-postconditions=#{checks.inspect} chosen=#{original_choices.inspect} foe_result=#{proof && proof[1,2]}")
    need(checks.values.all?,"native wild battle postconditions failed: #{checks.reject{|_,ok|ok}.keys.join(',')}")
    drive(rev)
    need(pos==[7011,*origin] && pilot.records.length==count+1 && !board.key?(ticket),
         "return after battle triggered a second encounter or left the path")
    @g01zc_hidden=true
    @g01zc_selected_level=original_choices.fetch(0).fetch(1)
    @g01zc_effective_level=proof.fetch(1).fetch(1)
    BlueGalarG01R.checkpoint("g01zc-native-hidden-skwovet-stock-2-journey-3-and-escape")
  end

  def self.g01y_late_route
    c=BlueGalarRoute01NativePages
    gate=BlueGalarRoute01PostWealdSourceGate
    cold_save=BlueGalarG01W
    route="Data/Map7011.rxdata"
    original=File.binread(route)
    scoped=nil
    home=pos
    need(home==[7021,24,7] && gate.wooloo_state($PokemonGlobal)==:detour,
         "Route 1 activated without the genuine dual receipt")
    cold_save.deadline=System.uptime+185
    digest=BlueGalarG01Y.mount
    EventHandlers.add(:on_game_map_setup,:g01y_watch_R01_source,proc do |id,raw,role|
      if id==7011
        cold_save.progress("g01y-maps-factory-setup-ids=#{raw.events.keys.sort.inspect}-role=#{role.tileset_name}")
      end
    end)
    EventHandlers.add(:on_enter_map,:g01y_watch_R01_event_mirror,proc do |_|
      if $game_map && $game_map.map_id==7011
        active=$game_map.events.map{|id,e|[id,e.character_name,e.through,$game_self_switches[[7011,id,"A"]]]}
        cold_save.progress("g01y-enter-R01-native-auth=#{c.report_authenticity($game_map).inspect} mirror=#{active.inspect}")
      end
    end)
    pickups=BlueGalarRoute01Pickups
    need(c::BINDINGS.keys.none?{|key|pickups.picked_up?(key)}, "Route 1 started with reused item receipts")
    scoped=g01y_pause_step_autosave
    walk(14,12)
    door_action(2,[14,13],BlueGalarG01R::OUT,[7000,9,18])
    walk(32,0)
    drive(8,[7011,14,25])
    $scene.updateMaps
    $scene.updateSpritesets
    Graphics.update
    if $game_map.events.empty? && BlueGalarG01Y.sha256(File.binread(route))==digest
      # Only an observed exact old no-event cached instance permits one
      # natural map-factory reload. Do not inject actor state or reposition.
      cold_save.progress("g01y-observed-old-no-event-map-natural-reentry")
      drive(2,[7000,32,0])
      walk(9,18)
      door_action(8,[9,17],BlueGalarG01R::IN,[7021,14,12])
      door_action(2,[14,13],BlueGalarG01R::OUT,[7000,9,18])
      walk(32,0)
      drive(8,[7011,14,25])
      $scene.updateMaps
      $scene.updateSpritesets
      Graphics.update
    end
    found=$game_map.events
    grass=verify_visible_and_terrain
    rows={map_auth:c.authentic_runtime?($game_map),five_events:found.keys.sort==c::ALL_IDS.sort,
      three_wooloo:c::FLOCK.keys.all?{|key|found[key] && found[key].character_name==c::WOOL && !found[key].through},
      two_items:c::BINDINGS.values.all?{|b|found[b[:id]] && found[b[:id]].character_name==c::ICON},
      forty_two_grass:grass.size==42,correct_gate:gate.wooloo_state($PokemonGlobal)==:detour,
      exact_disk_digest:BlueGalarG01Y.sha256(File.binread(route))==digest,native_colors:native_colors>4}
    cold_save.progress("g01y-late-R01-physical-arrival #{rows.inspect} "+
      "#{c.report_authenticity($game_map).inspect} "+
      "live=#{found.map{|id,e|[id,e.character_name,e.through,$game_self_switches[[7011,id,'A']]]}.inspect}")
    need(rows.values.all?,"late Route 1 native witness failed: #{rows.reject{|_,good|good}.keys.join(',')}")
    has_random=GameData::Encounter::DATA.values.any?{|rec|rec.map==7011}
    need(!has_random,"late Route 1 must not activate unreviewed natural encounters")
    g01za_boundary(digest,true)
    drive(8,[7011,14,24])
    blockers=c::FLOCK.values+c::BINDINGS.values.map{|b|b[:xy]}
    bypass=g01y_path([17,1],grass:true,blocked:blockers)
    need(bypass && bypass.size==44 && g01y_path([17,1],grass:false,blocked:blockers).nil?,
         "the live Wooloo did not force the exact approved 44-step land detour")
    grass_steps=0
    bypass.each do |dir|
      dx,dy,_=VECS.fetch(dir)
      next_tag=$game_map.terrain_tag($game_player.x+dx,$game_player.y+dy)
      if !@g01zb_step && next_tag && next_tag.id==:TallGrass
        g01zb_step(dir)
        g01zc_hidden_qa(digest)
      else
        drive(dir)
      end
      if $game_map.terrain_tag($game_player.x,$game_player.y).id==:TallGrass
        grass_steps+=1
        g01za_boundary(digest,false) unless @g01za_grass
      end
    end
    need(grass_steps>0 && @g01za_dry && @g01za_grass && @g01zb_step && @g01zb_turn && @g01zc_hidden && pos==[7011,17,1],"no physical encounter boundary proof")
    [[14,15],[14,17]].take(1).each do |stand|
      path=g01y_path(stand,grass:true,blocked:blockers)
      need(path,"no accessible authored central Wooloo stand")
      path.each{|dir|drive(dir)}
      g01y_action(7264,stand,c::STANDS.fetch(stand))
      need(!$game_player.passable?(*stand,c::STANDS.fetch(stand)) &&
           gate.wooloo_state($PokemonGlobal)==:detour,"native Wooloo no longer blocks the intended cell")
    end
    grants=[]
    [:east_paralyze_heal,:south_potion].each do |key|
      row=c::BINDINGS.fetch(key)
      item,want=pickups::ITEM_SPECS.fetch(key).values_at(:item,:quantity)
      path=g01y_path(row[:approach],grass:true,blocked:blockers)
      need(path,"reviewed item approach unreachable")
      path.each{|dir|drive(dir)}
      before=$bag.quantity(item)
      g01y_action(row[:id],row[:approach],row[:direction])
      need($bag.quantity(item)==before+want && pickups.picked_up?(key) &&
           $game_map.events[row[:id]].character_name=="" &&
           $game_map.events[row[:id]].through,"native item gain/unique receipt/hidden page differs")
      $game_player.turn_generic(row[:direction])
      if $game_player.check_event_trigger_there([0])
        i=pbMapInterpreter
        i.setup_starting_event
        need(!i.running? || (i.get_self.id==row[:id] && i.get_self.list.map(&:code)==[0]),
             "second Action selected a productive event instead of the consumed page")
        i.update if i.running?
      end
      need($bag.quantity(item)==before+want && pickups.picked_up?(key),"duplicate native item grant")
      blockers.delete(row[:xy])
      grants<<[key,want]
    end
    cold_save.progress("native-Route1-three-Wooloo-44-tall-grass-bypass-items-once")
    need(grants==[[:east_paralyze_heal,2],[:south_potion,1]] && c.authentic_runtime?($game_map) &&
         gate.wooloo_state($PokemonGlobal)==:detour && !BlueGalarRoute01PostWealdSourceGate.weald_after_mom(Object.new) &&
         cold_save.writes.empty?, "late Route 1 changed exact map, chapter, grants or saves")
    done,scoped=scoped,nil
    g01y_restore_step_autosave(done)
    @g01y_digest=digest
    @g01y_grass_steps=grass_steps
    true
  ensure
    g01y_restore_step_autosave(scoped) if scoped
    File.binwrite(route,original) if route && original
  end
end
