# G02A prospective Map7011 mount. Requires the reviewed base and stock source
# pins supplied by the isolated Windows runner; loading this file does nothing.
module BlueGalarRoute01NativePages
  extend self
  MAP=7011
  SIZE=[30,26].freeze
  BASE_SHA256="6b1aea56d138cc79dc30d2e4f5e50639ca12bc5fa1f247a45eac01e4c0144e07".freeze
  ROLE_SHA256="fdca4ef667c4db9cec85ea57a815d530b3404a1f44a34eee81f451d7c0f3360c".freeze
  BINDINGS={
    south_potion:{id:7261,xy:[21,20].freeze,approach:[21,19].freeze,direction:2}.freeze,
    east_paralyze_heal:{id:7262,xy:[25,12].freeze,approach:[26,12].freeze,direction:4}.freeze
  }.freeze
  FLOCK={7263=>[13,16].freeze,7264=>[14,16].freeze,7265=>[15,16].freeze}.freeze
  STANDS={[14,15].freeze=>2,[14,17].freeze=>8}.freeze
  ICON="Object ball".freeze
  WOOL="Followers/WOOLOO".freeze
  CROP_OCCLUDED=[[18,18],[21,17],[22,17],[23,16]].map(&:freeze).freeze
  ALL_IDS=(BINDINGS.values.map{|b|b[:id]}+FLOCK.keys).freeze
  PAGE_CLASSES=%w[RPG::Event RPG::Event::Page RPG::Event::Page::Condition RPG::Event::Page::Graphic
                  RPG::EventCommand RPG::MoveRoute RPG::MoveCommand].freeze

  def prepare!(raw,role,expected_role_slot:,verify_preimage:)
    raise "repeated or unauthenticated Route 1 build" if @plane || !verify_preimage.is_a?(Proc) ||
      !raw.is_a?(RPG::Map) || [raw.width,raw.height]!=SIZE || !raw.events.empty? ||
      !raw.encounter_list.empty? || !expected_role_slot.is_a?(Integer) ||
      raw.tileset_id!=expected_role_slot || role.id!=expected_role_slot || role.tileset_name!="QA_Galar_Peer_7011" ||
      verify_preimage.call(raw,role,BASE_SHA256,ROLE_SHA256)!=true
    cell_sets=BINDINGS.values.flat_map{|b|b.values_at(:xy,:approach)}+FLOCK.values+STANDS.keys
    raise "Route 1 contact collides with an authored prop or tall grass" unless cell_sets.uniq==cell_sets &&
      cell_sets.none?{|xy|CROP_OCCLUDED.include?(xy)} && cell_sets.all?{|xy|dry_cell?(raw,role,*xy)}
    raise "missing authenticated local event pictures" unless pbResolveBitmap("Graphics/Characters/"+ICON) &&
      pbResolveBitmap("Graphics/Characters/"+WOOL)
    out=Marshal.load(Marshal.dump(raw))
    BINDINGS.each do |key,b|
      name=BlueGalarRoute01Pickups::ITEM_SPECS.fetch(key).fetch(:event_name)
      call="BlueGalarRoute01NativePages.pickup!(:#{key}, self)"
      out.events[b[:id]]=event(b[:id],b[:xy],name,ICON,call,removed:true)
    end
    FLOCK.each do |id,xy|
      call=id==7264 ? "BlueGalarRoute01NativePages.wooloo!(self)" : nil
      out.events[id]=event(id,xy,"GALAR_R01_WOOLOO_#{id}",WOOL,call,removed:false)
    end
    @plane=Marshal.dump(out.data).freeze
    @pages=out.events.transform_values{|e|Marshal.dump(e).freeze}.freeze
    @canonical_events=out.events.transform_values{|e|event_signature(e)}.freeze
    raise "event overlay changed reviewed tiles or encounter list" unless @plane==Marshal.dump(raw.data) &&
      out.encounter_list.empty? && out.events.keys.sort==ALL_IDS.sort
    out
  end

  # The external host pins final serialized Map7011 and exact authored binding.
  # This class never enables a production pin and never invents a save token.
  def bind!(revision:,binding_sha256:,verify_mounted:)
    raise "no verified isolated Route 1 recipe" unless @plane && @pages && !@live &&
      [revision,binding_sha256].all?{|h|h.is_a?(String) && h.match?(/\A[0-9a-f]{64}\z/)} &&
      verify_mounted.is_a?(Proc) && verify_mounted.call(MAP,revision,@plane,@pages)==true
    risk_limiter=proc do |m,rev,coordinates|
      @live && rev==revision && coordinates==BINDINGS && m.equal?($game_map) &&
        authentic_runtime?(m) && verify_mounted.call(MAP,rev,@plane,@pages)==true
    end
    BlueGalarRoute01Pickups.configure!(revision:revision,binding_sha256:binding_sha256,
      bindings:BINDINGS,attest_scene:risk_limiter,
      read_weald_receipt:BlueGalarRoute01PostWealdSourceGate.method(:weald_after_mom).to_proc)
    @live=true
    EventHandlers.add(:on_enter_map,:galar_r01_approved_native_event_mirror,proc{|_|refresh! if active_map?})
  end

  def active_map?
    @live && $game_map && $game_map.map_id==MAP
  end
  def authentic_runtime?(m)
    return false unless m && m.map_id==MAP && [m.width,m.height]==SIZE && m.events.keys.sort==ALL_IDS.sort &&
      Marshal.dump(m.data)==@plane && @pages
    m.events.all? do |id,event|
      current=event.instance_variable_get(:@event)
      @canonical_events[id] && event_signature(current)==@canonical_events[id]
    end
  end
  # Read-only diagnostics. Do not rewrite the trusted map or the save state.
  def report_authenticity(m)
    {id:m.map_id,dims:[m.width,m.height],expected:ALL_IDS.sort,actual:m.events.keys.sort,
     plane:Marshal.dump(m.data)==@plane,
     page_bytes:m.events.transform_values{|e|Marshal.dump(e.instance_variable_get(:@event))}.
       to_h{|id,bytes|[id,@pages && @pages[id]==bytes]},
     canonical_diff:m.events.to_h{|id,e|[id,signature_diff(@canonical_events[id],
                       event_signature(e.instance_variable_get(:@event)),id.to_s)]},live:!!@live}
  end
  def refresh!
    return false unless active_map? && authentic_runtime?($game_map) && $game_self_switches
    stage=BlueGalarRoute01PostWealdSourceGate.wooloo_state($PokemonGlobal)
    BINDINGS.each do |key,b|
      shown=stage!=:not_started
      $game_self_switches[[MAP,b[:id],"A"]]=shown
      $game_self_switches[[MAP,b[:id],"B"]]=shown && BlueGalarRoute01Pickups.picked_up?(key)
    end
    FLOCK.each_key{|id|$game_self_switches[[MAP,id,"A"]]=stage==:detour}
    $game_map.need_refresh=true
    true
  end
  def pickup!(key,interpreter)
    result=BlueGalarRoute01Pickups.claim!(key,interpreter)
    refresh! if result==:granted
    result
  end
  def wooloo!(interpreter)
    return :not_ready unless active_map? && authentic_runtime?($game_map) &&
      BlueGalarRoute01PostWealdSourceGate.wooloo_state($PokemonGlobal)==:detour &&
      $game_system.map_interpreter.equal?(interpreter) && interpreter.running? &&
      STANDS[[$game_player.x,$game_player.y]]==$game_player.direction
    actor=$game_map.events[7264]
    return :wrong_contact unless actor.equal?(interpreter.get_self) &&
      [actor.x,actor.y]==FLOCK[7264] && actor.trigger==0 && actor.character_name==WOOL &&
      interpreter.instance_variable_get(:@list).equal?(actor.list)
    pbMessage(_INTL("Mééé!"))
    :blocked
  end

  private

  def event_signature(value,depth=0)
    raise "unexpected nested RPG event page structure" if depth>16
    case value
    when NilClass,TrueClass,FalseClass,Integer,Symbol
      [value.class.name,value].freeze
    when String
      ["String.bytes",value.b.dup.freeze].freeze
    when Array
      ["Array",value.map{|x|event_signature(x,depth+1)}.freeze].freeze
    else
      name=value.class.name
      raise "unverified RPG Event page data class #{name}" unless PAGE_CLASSES.include?(name)
      [name,value.instance_variables.sort.to_h{|field|[field,event_signature(value.instance_variable_get(field),depth+1)]}.freeze].freeze
    end
  end
  def signature_diff(want,have,path)
    return nil if want==have
    return [path,want && want[0],have && have[0]] unless want && have && want[0]==have[0]
    left,right=want[1],have[1]
    if left.is_a?(Hash) && right.is_a?(Hash)
      if left.keys!=right.keys
        return [path, left.keys-right.keys,right.keys-left.keys]
      end
      left.each_key do |key|
        result=signature_diff(left[key],right[key],"#{path}.#{key}")
        return result if result
      end
    elsif left.is_a?(Array) && right.is_a?(Array)
      return [path,left.size,right.size] unless left.size==right.size
      left.each_index do |index|
        result=signature_diff(left[index],right[index],"#{path}[#{index}]")
        return result if result
      end
    end
    [path,"expected=#{left.inspect[0,90]}","actual=#{right.inspect[0,90]}"]
  end

  def dry_cell?(raw,role,x,y)
    ids=(0...raw.data.zsize).map{|z|raw.data[x,y,z]}.reject(&:zero?)
    !ids.empty? && ids.all?{|t|(role.passages[t]&15)!=15 && role.terrain_tags[t]!=10}
  end
  def event(id,xy,name,sprite,code,removed:)
    ev=RPG::Event.new(*xy)
    ev.id,ev.name=id,name
    hidden=page(nil,nil,nil)
    shown=page("A",sprite,code)
    ev.pages=removed ? [hidden,shown,page("B",nil,nil)] : [hidden,shown]
    ev
  end
  def page(switch,sprite,code)
    page=RPG::Event::Page.new
    if switch
      page.condition.self_switch_valid=true
      page.condition.self_switch_ch=switch
    end
    page.graphic.character_name=sprite || ""
    page.graphic.direction=2
    page.direction_fix=true
    page.walk_anime=false
    page.step_anime=false
    page.through=sprite.nil?
    page.trigger=0
    page.list=(code ? [RPG::EventCommand.new(355,0,[code])] : [])+[RPG::EventCommand.new(0,0,[])]
    page
  end
end
