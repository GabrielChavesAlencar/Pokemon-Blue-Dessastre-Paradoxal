# frozen_string_literal: true
# Candidate runtime glue. Pure until a reviewed separate mount explicitly calls attach!.
module BlueGalarWealdChapter
  extend self

  REVISION="195bd9fac5bc8df066175f3e62c8aac2688d051e89758248a77969b5c7dc9261".freeze
  KEY=:@blue_galar_initial_weald_v2
  RETURN="galar.story.initial-weald-return.v1".freeze
  MOM="galar.story.post-weald-mom-balls.v1".freeze
  SIZE={7000=>[51,33].freeze,7021=>[39,14].freeze,7022=>[50,72].freeze}.freeze
  LEON="NPC_SWSH_Leon".freeze
  MOTHER="NPC_SWSH_Mom".freeze
  WOOLOO="Followers/WOOLOO".freeze
  # Representation: map, event, name, actor tile, player tile, trigger, facing, graphic.
  CONTACT={
    chase:[7000,7022,"GALAR_WEALD_A_FROM_POSTWICK",[0,30],[1,30],0,4,""],
    exit:[7022,7022,"GALAR_WEALD_A_FROM_WEALD",[49,66],[48,66],0,6,""],
    first:[7022,7201,"GALAR_WEALD_STORY_FIRST_SKWOVET",[39,65],[39,65],1,nil,""],
    rookidee:[7022,7202,"GALAR_WEALD_STORY_ROOKIDEE",[27,31],[27,31],1,nil,""],
    second:[7022,7203,"GALAR_WEALD_STORY_SECOND_SKWOVET",[35,28],[35,28],1,nil,""],
    fog:[7022,7204,"GALAR_WEALD_STORY_FOG",[37,27],[37,27],1,nil,""],
    bridge:[7022,7205,"GALAR_WEALD_STORY_STONE_BRIDGE",[22,32],[22,32],1,nil,""],
    cry_one:[7022,7206,"GALAR_WEALD_STORY_CRY_ONE",[30,29],[30,29],1,nil,""],
    cry_two:[7022,7207,"GALAR_WEALD_STORY_CRY_TWO",[36,27],[36,27],1,nil,""],
    mom:[7021,7208,"GALAR_WEALD_STORY_MOM",[24,6],[24,7],0,8,MOTHER],
    rescue:[7022,7211,"GALAR_WEALD_STORY_LEON_RESCUE",[38,27],[37,27],0,6,LEON]
  }.transform_values {|row| row[3].freeze; row[4].freeze; row[2].freeze; row[7].freeze; row.freeze}.freeze
  BEATS=[:first,:bridge,:rookidee,:cry_one,:second,:cry_two,:fog,:rescue].freeze
  WILD=[:first,:rookidee,:second].freeze
  CAST={
    7210=>[7000,"GALAR_WEALD_WOOLOO_CHASE",[3,29].freeze,WOOLOO].freeze,
    7212=>[7022,"GALAR_WEALD_WOOLOO_SAFE",[37,28].freeze,WOOLOO].freeze
  }.freeze
  DEST={
    in:[0,7022,48,66,4,0].freeze,
    out:[0,7000,1,30,6,0].freeze,
    rescue:[0,7000,1,30,6,0].freeze
  }.freeze

  def attach!(revision:, verify_map:, appearance:, recover_at:)
    raise ArgumentError,"unverified or repeated Weald chapter binding" if @verify_map || revision!=REVISION ||
      ![verify_map,appearance,recover_at].all?{|v|v.is_a?(Proc)}
    BlueGalarWealdBattleRuntime.configure!(revision:revision,appearance:appearance,attest:method(:attest_battle).to_proc)
    @verify_map,@recover_at=verify_map,recover_at
    EventHandlers.add(:on_leave_map,:blue_galar_weald_chapter_depart,proc{|id,map| observe_depart(id,map)})
    EventHandlers.add(:on_enter_map,:blue_galar_weald_chapter_arrive,proc{|id| observe_arrive(id)})
    nil
  end

  # The event page invokes this as a conditional branch before its single, fixed command 201.
  # First Action runs the pursuit only. Second Action may transfer to the actual V2 lip.
  def arm!(interpreter, kind)
    @pending=nil if @pending && !$game_temp&.player_transferring
    return false if @pending || @busy || !@verify_map || !DEST.key?(kind)
    key={in: :chase,out: :exit,rescue: :rescue}.fetch(kind)
    contact=event_contact(interpreter,key)
    return false unless contact && transfer_page?(contact,interpreter,kind)
    identity=current_identity
    return false unless identity
    s=state(identity)
    return false if s==:bad || (s && s[:returned])
    if kind==:in
      return false unless BlueGalarWealdDoor.allowed?(interpreter,:postwick)
      if !s
        play_chase(interpreter,contact,identity)
        return false
      end
      return false if s[:inside]
    else
      return false unless s && s[:inside]
      if kind==:out
        return false unless BlueGalarWealdDoor.allowed?(interpreter,:weald)
      else
        return false unless BEATS[s[:next]]==:rescue && play_rescue(interpreter,contact,identity,s)
      end
    end
    @pending={kind:kind,phase:s,context:context(identity),
              src:$game_map,from:[$game_player.x,$game_player.y,$game_player.direction],
              contact:contact,list:contact.list,interpreter:interpreter}
    true
  end

  # Runs as an RMXP script command immediately after the engine resumes from
  # command 201. :on_enter_map itself precedes moveto for Action transfers.
  def finish!(interpreter, kind)
    p,@pending=@pending,nil
    d=DEST[kind]
    return false unless p && d && p[:kind]==kind && p[:departed] && p[:target].equal?($game_map) &&
      p[:arrived] && p[:interpreter].equal?(interpreter) && $game_system.map_interpreter.equal?(interpreter) &&
      interpreter.running? && interpreter.instance_variable_get(:@list).equal?(p[:list]) &&
      current_context?(p[:context]) && !$game_temp.player_transferring && map_ok?(d[1]) &&
      [$game_player.x,$game_player.y,$game_player.direction]==d[2,3]
    s=p[:phase]
    return false unless s.equal?(state(p[:context][3]))
    if kind==:rescue
      write_state(identity_state(s,inside:false,next_index:BEATS.length,returned:true))
      set_switch(7022,CONTACT.fetch(:rescue)[1],"B",true)
      set_switch(7022,7212,"B",true)
    else
      write_state(identity_state(s,inside:(kind==:in)))
    end
    true
  end

  def beat!(interpreter,key)
    return :busy if @busy
    return :wrong_contact unless BEATS.include?(key) && key!=:rescue && event_contact(interpreter,key)
    ix=current_identity
    s=ix && state(ix)
    return :not_ready unless s.is_a?(Hash) && s[:inside] && !s[:returned] && BEATS[s[:next]]==key
    snapshot=context(ix)
    mine=Object.new
    @busy=mine
    step=case key
         when *WILD then BlueGalarWealdBattleRuntime.encounter(interpreter,key)
         when :fog then BlueGalarWealdBattleRuntime.fog(interpreter)
         when :bridge then :cue
         when :cry_one,:cry_two
           pbSEPlay("Cries/WOOLOO",60,100)
           pbMessage(_INTL("Um som vindo de dentro da mata..."))
           :cue
         end
    return :interrupted unless current_context?(snapshot) && s.equal?(state(ix))
    if step==:loss_retry
      # No authored teleport; checker verifies a stock safe recovery if the
      # engine already moved the player (or lets them retry in place).
      if $game_map.map_id!=7022 && @recover_at.call($game_map,$game_player)==true
        write_state(identity_state(s,inside:false))
      end
      return :retry
    end
    accepted=WILD.include?(key) ? [:won,:fled].include?(step) : key==:fog ? step==:fog_disperse : step==:cue
    return :retry unless accepted && event_contact(interpreter,key)
    if key==:fog
      set_switch(7022,CONTACT.fetch(:rescue)[1],"A",true)
      set_switch(7022,7212,"A",true)
    end
    write_state(identity_state(s,next_index:s[:next]+1))
    :advanced
  ensure
    @busy=nil if mine && @busy.equal?(mine)
  end

  def mother!(interpreter)
    return :busy if @busy
    return :wrong_contact unless event_contact(interpreter,:mom)
    ix=current_identity
    s=ix && state(ix)
    return :not_ready unless s.is_a?(Hash) && s[:returned]
    return :already_granted if s[:mom]
    bag=$bag
    item=:POKEBALL
    return :bad_bag unless bag && GameData::Item.try_get(item)
    before=bag.quantity(item)
    return :bad_bag unless before.is_a?(Integer) && before>=0
    snapshot=context(ix)
    mine=Object.new
    @busy=mine
    begin
      added=bag.add_all(item,5)
      count=bag.quantity(item)
      same=bag.equal?($bag) && current_context?(snapshot) && s.equal?(state(ix)) && event_contact(interpreter,:mom)
      return :bag_refused if added==false && count==before && same
      unless added==true && count==before+5 && same
        raise "Weald Mom grant changed count or left the authenticated slot"
      end
      write_state(identity_state(s,mom:true))
    rescue StandardError
      extra=bag.quantity(item)-before
      if extra>0
        raise "Weald Mom rollback failed" unless bag.remove_all(item,extra) && bag.quantity(item)==before
      elsif extra<0
        raise "Weald Mom grant unexpectedly removed existing Poké Balls"
      end
      raise
    end
    :granted
  ensure
    @busy=nil if mine && @busy.equal?(mine)
  end

  # Pure read adapters for the two separate same-slot consumers.
  def read_weald(meta); receipt(meta,false); end
  def read_mom(meta); receipt(meta,true); end

  private

  def current_identity
    return nil unless @verify_map && $player && $PokemonGlobal && defined?(BlueRegions) &&
      BlueRegions.snapshot&.fetch("current",nil)=="GALAR"
    s=BlueGalarApprovedOpening.starter_receipt
    h=BlueGalarFirstHopBattle.completion_receipt
    return nil unless s && h && s[:owner_id]==h[:owner_id] && s[:owner_id]==$player.id &&
      s[:personal_id]==h[:starter_personal_id] && s[:personal_id].is_a?(Integer) &&
      s[:personal_id].between?(0,0xffffffff) && [1,2,5].include?(h[:decision])
    [s[:owner_id],s[:personal_id]].freeze
  end

  def state(ix)
    return :bad unless ix
    return nil unless $PokemonGlobal.instance_variable_defined?(KEY)
    s=$PokemonGlobal.instance_variable_get(KEY)
    return :bad unless s.is_a?(Hash) && s.keys.sort==[:inside,:mom,:next,:owner,:returned,:schema,:starter] &&
      s[:schema].eql?(1) && [s[:owner],s[:starter]]==ix && s[:next].is_a?(Integer) &&
      s[:next].between?(0,BEATS.length) && [:inside,:returned,:mom].all?{|key|[true,false].include?(s[key])} &&
      !(s[:returned] && (s[:inside] || s[:next]!=BEATS.length)) && !(s[:mom] && !s[:returned]) &&
      !(s[:next]==BEATS.length && !s[:returned])
    s
  end

  def identity_state(s,inside:s[:inside],next_index:s[:next],returned:s[:returned],mom:s[:mom])
    s.merge(inside:inside,next:next_index,returned:returned,mom:mom).freeze
  end

  def write_state(s)
    $PokemonGlobal.instance_variable_set(KEY,s.freeze)
  end

  def receipt(meta,mom)
    return nil unless meta && meta.equal?($PokemonGlobal)
    ix=current_identity
    s=ix && state(ix)
    return nil unless s.is_a?(Hash) && s[:returned] && (!mom || s[:mom])
    {schema:1,milestone:mom ? MOM : RETURN,owner_id:ix[0],starter_personal_id:ix[1]}.freeze
  end

  def map_ok?(id)
    @verify_map && $game_map && $game_map.map_id==id &&
      [$game_map.width,$game_map.height]==SIZE.fetch(id) && @verify_map.call($game_map,REVISION)==true
  end

  def event_contact(interpreter,key)
    m,id,name,xy,stand,trigger,face,graphic=CONTACT.fetch(key)
    return nil unless map_ok?(m) && interpreter && $game_system && $game_player &&
      interpreter.equal?($game_system.map_interpreter) && interpreter.running? &&
      [$game_player.x,$game_player.y]==stand && (!face || $game_player.direction==face)
    e=$game_map.events[id]
    return nil unless e && e.equal?(interpreter.get_self) && e.map_id==m && e.name==name && e.trigger==trigger &&
      [e.x,e.y]==xy && e.character_name==graphic && interpreter.instance_variable_get(:@list).equal?(e.list)
    e
  end

  def transfer_page?(event,interpreter,kind)
    list=interpreter.instance_variable_get(:@list)
    list.equal?(event.list) && list.map(&:code)==[111,201,355,0,412,0] &&
      list[0].parameters==[12,"BlueGalarWealdChapter.arm!(self, :#{kind})"] &&
      list[1].parameters==DEST.fetch(kind) && list[2].parameters==["BlueGalarWealdChapter.finish!(self, :#{kind})"]
  end

  def context(ix); [$player,$PokemonGlobal,$game_temp,ix]; end
  def current_context?(c)
    $player.equal?(c[0]) && $PokemonGlobal.equal?(c[1]) && $game_temp.equal?(c[2]) && current_identity==c[3]
  end

  def observe_depart(id,map)
    p=@pending
    return unless p
    d=DEST.fetch(p[:kind])
    unless !p[:departed] && d[1]==id && map && map.map_id==id && $game_map.equal?(p[:src]) &&
      current_context?(p[:context]) && [$game_player.x,$game_player.y,$game_player.direction]==p[:from] &&
      $game_system.map_interpreter.equal?(p[:interpreter]) && p[:interpreter].instance_variable_get(:@list).equal?(p[:list]) &&
      $game_temp.player_new_map_id==id &&
      [$game_temp.player_new_x,$game_temp.player_new_y,$game_temp.player_new_direction]==d[2,3]
      @pending=nil
      return
    end
    p[:departed]=true
    p[:target]=map
  end

  def observe_arrive(previous_id)
    p=@pending
    return unless p
    unless p[:departed] && !p[:arrived] && p[:src].map_id==previous_id &&
      p[:target].equal?($game_map) && current_context?(p[:context])
      @pending=nil
      return
    end
    p[:arrived]=true
  end

  def attest_battle(key,map,event,interpreter,starter)
    ix=current_identity
    s=ix && state(ix)
    @busy && map.equal?($game_map) && event_contact(interpreter,key).equal?(event) &&
      s.is_a?(Hash) && s[:inside] && !s[:returned] && BEATS[s[:next]]==key &&
      starter[:owner_id]==ix[0] && starter[:personal_id]==ix[1]
  end

  def cast(id,check_origin=true)
    m,name,xy,graphic=CAST.fetch(id)
    return nil unless map_ok?(m)
    e=$game_map.events[id]
    return nil unless e && e.map_id==m && e.name==name && e.character_name==graphic && (!check_origin || [e.x,e.y]==xy)
    e
  end

  def set_switch(mid,id,key,val)
    $game_self_switches[[mid,id,key]]=val
    $game_map.need_refresh=true if $game_map && $game_map.map_id==mid
  end

  def play_chase(interpreter,actor,ix)
    wooloo=cast(7210)
    return false unless wooloo
    c=context(ix)
    pbSEPlay("Cries/WOOLOO",70,100)
    pbMessage(_INTL("O Wooloo passou pela cerca. Hop: Vamos atrás dele!"))
    pbMoveRoute(wooloo,[PBMoveRoute::LEFT,PBMoveRoute::LEFT,PBMoveRoute::LEFT],true)
    return false unless current_context?(c) && event_contact(interpreter,:chase).equal?(actor) &&
      cast(7210,false).equal?(wooloo) && [wooloo.x,wooloo.y]==[0,29] && state(ix).nil?
    set_switch(7000,7210,"A",true)
    write_state({schema:1,owner:ix[0],starter:ix[1],inside:false,next:0,returned:false,mom:false})
    true
  end

  def play_rescue(interpreter,actor,ix,s)
    wooloo=cast(7212)
    return false unless wooloo
    c=context(ix)
    pbSEPlay("Cries/WOOLOO",70,100)
    pbMessage(_INTL("Leon: Encontrei o Wooloo. Ele está são e salvo! Vamos voltar juntos."))
    current_context?(c) && event_contact(interpreter,:rescue).equal?(actor) &&
      cast(7212).equal?(wooloo) && state(ix).equal?(s)
  end
end
