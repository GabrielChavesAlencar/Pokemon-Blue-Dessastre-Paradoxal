# G01U: authored chapter page overlay, genuine early denial/pursuit and
# native in/out. Deliberately no ordinary wild loss, fog appearance or rescue.
module BlueGalarG01U
  class << self
    attr_accessor :plane_bytes,:dialogue,:closed
  end
  # The bundled mkxp Ruby does not load every native Digest extension.
  # SHA-1 here checks the same exact Git blob identity as the pinned source.
  # It is not a global monkeypatch and is cross-checked against host hashlib.
  def self.sha1_hexdigest(input)
    return Digest::SHA1.hexdigest(input) if defined?(Digest::SHA1)
    mask=0xffffffff
    rotate=proc{|value,bits| ((value<<bits)|(value>>(32-bits)))&mask}
    length=input.bytesize*8
    data=input.b+"\x80".b
    data << ("\0".b*((56-data.bytesize%64)%64))
    data << [length>>32,length&mask].pack("N2")
    h=[0x67452301,0xefcdab89,0x98badcfe,0x10325476,0xc3d2e1f0]
    data.unpack("N*").each_slice(16) do |w|
      16.upto(79){|i|w[i]=rotate.call(w[i-3]^w[i-8]^w[i-14]^w[i-16],1)}
      a,b,c,d,e=*h
      80.times do |i|
        f,k=case i
            when 0..19 then [(b&c)|((~b)&d),0x5a827999]
            when 20..39 then [b^c^d,0x6ed9eba1]
            when 40..59 then [(b&c)|(b&d)|(c&d),0x8f1bbcdc]
            else [b^c^d,0xca62c1d6]
            end
        a,b,c,d,e=(rotate.call(a,5)+f+e+k+w[i])&mask,a,rotate.call(b,30),c,d
      end
      h=h.zip([a,b,c,d,e]).map{|left,right|(left+right)&mask}
    end
    h.map{|x|"%08x"%x}.join
  end
  # Real USE reaches only the native text display loop for authored pursuit.
  module CueTap
    def trigger?(key,*args)
      u=BlueGalarG01U
      caller_name=caller_locations(1,9).find{|l|l.base_label!="trigger?"}&.base_label
      if u.dialogue && key==Input::USE && caller_name=="pbMessageDisplay" &&
        System.uptime-u.closed.to_f>0.20
        u.closed=System.uptime
        return true
      end
      super
    end
  end
end

module BlueGalarG01LWindows
  def self.g01u_stage_blueprint(town,home,forest,roles)
    u=BlueGalarG01U
    c=BlueGalarWealdChapter
    q=BlueGalarWealdEventBlueprint
    cohort={7000=>town,7021=>home,7022=>forest}
    expected={7000=>"QA_Galar_Peer_7000",7021=>"QA_Galar_Home_7021",7022=>"QA_Galar_Weald_7022_V2"}
    ep={7000=>[1,2,3,7022],7021=>[1],7022=>[7022]}
    need(cohort.all?{|id,m| m.events.keys.sort==ep.fetch(id) && m.encounter_list.empty? &&
                            roles[m.tileset_id].tileset_name==expected.fetch(id)},
         "authored preimage, event or role differs")
    need(u.sha1_hexdigest("abc")=="a9993e364706816aba3e25717850c26c9cd0d89d",
         "bundled native Git SHA-1 crosscheck failed")
    u.plane_bytes=cohort.transform_values{|m|Marshal.dump(m.data).freeze}.freeze
    plane_for=proc do |map,m,rev|
      rev==c::REVISION && m && u.plane_bytes[map]==Marshal.dump(m.data)
    end
    passage=proc do |id,x,y|
      raw=cohort.fetch(id)
      role=roles.fetch(raw.tileset_id)
      ids=(0...raw.data.zsize).map{|z|raw.data[x,y,z]}.reject{|v|v.zero?}
      if ids.empty? || ids.uniq.size>3
        nil
      elsif ids.all?{|t| (role.passages[t]&15)==15}
        :sealed
      elsif ids.all?{|t| (role.passages[t]&15)!=15 && role.terrain_tags[t]!=10}
        :dry
      end
    end
    patched=q.build(cohort,donor_root:Dir.pwd,verify_map:plane_for,passable_role:passage)
    need(patched.all?{|id,m|plane_for.call(id,m,c::REVISION) && m.encounter_list.empty?},
         "native chapter overlay changed approved layers or encounters")
    need(patched[7000].events.keys.sort==[1,2,3,7022,7210] &&
         patched[7021].events.keys.sort==[1,7208] &&
         patched[7022].events.keys.sort==[7022,7201,7202,7203,7204,7205,7206,7207,7211,7212],
         "mount lost or replaced an unrelated event")
    verify_active=proc{|m,rev|plane_for.call(m.map_id,m,rev)}
    # Those beats are out of scope until visual and native blackout evidence
    # exist. Neither closure can grant a fog appearance or a fake recovery.
    c.attach!(revision:c::REVISION,verify_map:verify_active,appearance:proc{|_|nil},recover_at:proc{|_,_|false})
    Input.singleton_class.prepend(u::CueTap)
    patched.values_at(7000,7021,7022)
  end

  def self.g01u_event(side,expect_transfer)
    c=BlueGalarWealdChapter
    mid,id,name,cap,stand,trigger,face,graphic=c::CONTACT.fetch(side)
    felt=pos
    need(felt==[mid,*stand] && idle? && trigger==0,"invalid native chapter action approach")
    actor=$game_map.events.fetch(id)
    need(actor.name==name && [actor.x,actor.y]==cap && actor.character_name==graphic &&
         !actor.starting && !actor.over_trigger? && actor.trigger==0,
         "wrong live chapter page or sprite")
    $game_player.turn_generic(face)
    need($game_player.check_event_trigger_there([0]) && actor.starting,"native USE did not choose the chapter event")
    interpreter=pbMapInterpreter
    interpreter.setup_starting_event
    need(interpreter.get_self.equal?(actor) && interpreter.running?,"native interpreter missed exact chapter event")
    u=BlueGalarG01U
    u.dialogue=true
    u.closed=0
    deadline=System.uptime+40
    while interpreter.running? && !$game_temp.player_transferring
      Graphics.update
      Input.update
      interpreter.update
      need(System.uptime<deadline,"native chapter event did not finish before its deadline")
    end
    if expect_transfer
      kind={chase: :in,exit: :out}.fetch(side)
      target=c::DEST.fetch(kind)
      need($game_temp.player_transferring && actor.list.map(&:code)==[111,201,355,0,412,0] &&
           actor.list[1].parameters==target,"chapter did not request authentic native Action transfer")
      $scene.transfer_player
      while interpreter.running?
        Graphics.update
        Input.update
        interpreter.update
        need(System.uptime<deadline,"chapter transfer did not finish its native script")
      end
      need(idle? && pos==target.values_at(1,2,3) && $game_player.direction==target[4],
           "chapter arrived at the wrong native location")
      @actions<<[mid,*pos]
    else
      need(idle? && pos==felt,"a denied or pursuit-only Action unexpectedly moved the player")
    end
  ensure
    u.dialogue=false if u
  end

  def self.g01u_early_mom
    c=BlueGalarWealdChapter
    @actions=[]
    count=$bag.quantity(:POKEBALL)
    saved=pos
    need($game_map.events.key?(7208) && native_colors>4,
         "authored Mom absent or the physically reloaded house did not render")
    BlueGalarG01R.checkpoint("native-Weald-authored-Mom-rendered-after-native-reentry")
    walk(24,7)
    g01u_event(:mom,false)
    need($bag.quantity(:POKEBALL)==count && c.read_mom($PokemonGlobal).nil? &&
         c.read_weald($PokemonGlobal).nil?,"Mom granted an early gift")
    walk(*saved.values_at(1,2))
    BlueGalarG01R.checkpoint("native-Weald-early-Mom-denied")
  end

  def self.g01u_pre_hop_wooloo_denial
    c=BlueGalarWealdChapter
    saved=pos
    walk(1,30)
    native=$game_map.events.fetch(7210)
    need([native.x,native.y]==[3,29] && native.character_name==c::WOOLOO &&
          !$game_self_switches[[7000,7210,"A"]],"authenticated Wooloo preimage missing")
    g01u_event(:chase,false)
    need([native.x,native.y]==[3,29] && !$PokemonGlobal.instance_variable_defined?(c::KEY),
         "early native chase emitted its state")
    walk(*saved.values_at(1,2))
    BlueGalarG01R.checkpoint("native-Weald-early-chase-denied")
  end

  def self.g01u_chase_enter_return(hop)
    c=BlueGalarWealdChapter
    need(hop && BlueGalarFirstHopBattle.completion_receipt==hop &&
         BlueGalarWealdDoor.legitimate_visit?(:postwick) &&
         !$PokemonGlobal.instance_variable_defined?(c::KEY),"Weald chase lacks initial bound Hop outcome")
    walk(1,30)
    wool=$game_map.events.fetch(7210)
    need([wool.x,wool.y]==[3,29] && wool.character_name==c::WOOLOO && native_colors>4,
         "native authenticated Wooloo character not staged at origin")
    g01u_event(:chase,false)
    state=$PokemonGlobal.instance_variable_get(c::KEY)
    need([wool.x,wool.y]==[0,29] && $game_self_switches[[7000,7210,"A"]] &&
         state && state[:owner]==hop[:owner_id] && state[:starter]==hop[:starter_personal_id] &&
         state[:next]==0 && !state[:inside] && !state[:returned] && !state[:mom] &&
         c.read_weald($PokemonGlobal).nil? && c.read_mom($PokemonGlobal).nil?,
         "genuine Wooloo movement did not yield only the chase phase")
    BlueGalarG01R.checkpoint("native-Wooloo-7210-real-three-step-chase")
    g01u_event(:chase,true)
    interior=$PokemonGlobal.instance_variable_get(c::KEY)
    need(interior && interior[:inside] && !interior[:returned] && interior[:next]==0 &&
         $game_map.events.keys.sort==[7022,7201,7202,7203,7204,7205,7206,7207,7211,7212] &&
         $game_map.events[7211].character_name=="" && $game_map.events[7212].character_name=="" &&
         !MapFactoryHelper.mapsConnected?(7000,7022) && verify_visible_and_terrain.empty? && native_colors>4,
         "native first entrance did not persist the chapter arrival, revealed rescue or activated wild grass")
    # Do not step on untested authored encounter contacts; voluntary return is
    # a distinct honest path and cannot be treated as the Leon rescue.
    g01u_event(:exit,true)
    returned=$PokemonGlobal.instance_variable_get(c::KEY)
    need(returned && !returned[:inside] && returned[:next]==0 && !returned[:returned] && !returned[:mom] &&
         c.read_weald($PokemonGlobal).nil? && c.read_mom($PokemonGlobal).nil? && Dir.empty?(@saves) &&
         @actions==[[7000,7022,48,66],[7022,7000,1,30]] &&
         BlueGalarFirstHopBattle.completion_receipt==hop,
         "voluntary native out-and-back wrongly awarded rescue/reward, changed Hop identity, or wrote a save")
    BlueGalarG01R.checkpoint("native-Weald-chase-entrance-voluntary-exit-no-story-receipt")
  end
end
