# Inactive candidate. Does not create or grant another Type: Null.
module MapIDGalarTypeNullMemories
  extend self
  KEY=:@mapid_galar_type_null_memories_v1
  IDS=%i[FIREMEMORY WATERMEMORY ELECTRICMEMORY GRASSMEMORY ICEMEMORY FIGHTINGMEMORY POISONMEMORY GROUNDMEMORY FLYINGMEMORY PSYCHICMEMORY BUGMEMORY ROCKMEMORY GHOSTMEMORY DRAGONMEMORY DARKMEMORY STEELMEMORY FAIRYMEMORY].freeze
  PINS={"Data/items.dat"=>"abfc97dafad3dce891dfaffebc4b0304700b58b10dfde688b15174af4357daf7","Data/blue-galar-finale/NativeFinaleMount.rb"=>"9c657d85614d6bddf680e218ac2fa214d1cbbf40e457fdb52fb6e3390ce46471","Data/blue-galar-finale/NativeSceneRunner.rb"=>"1689bf48991e5125f8104d32c37e7df58919cc74821168cbad897ad0378a31b0","Data/blue-galar-finale/MapIDGalarFinale.rb"=>"219b09c53e616ffb3e71828bc32acd5dbc2f45192bdde4779f52d78a5f72d32e","Data/blue-galar-finale/NativeLocalTitle.rb"=>"b7a2511e0a9d7518d3e4cebe400bae56172026b3ca2407707d500fc91a1fef93","Data/blue-galar-finale/event_tables.json"=>"6eedf930c14927c4256b8db614ec222f25be62ea11341ae1af86397e6c618514"}.freeze
  MAP=7037;EID=12017;POS=[8,10].freeze;FRONT=[8,11].freeze
  def sources_ok?
    PINS.all?{|p,h|File.file?(p)&&BlueMapIDKalosStartSeal.crypto.sha256(File.binread(p)).downcase==h}
  end
  def valid_items?
    IDS.size==17 && IDS.uniq.size==17 && IDS.all?{|id|i=GameData::Item.try_get(id);i && i.id==id && i.pocket==6}
  end
  def proof
    return nil unless defined?(MapIDGalarFinaleMount)&&MapIDGalarFinaleMount.mounted? && $player && $PokemonGlobal && $bag
    o=$player.id; return nil unless o.is_a?(Integer) && MapIDGalarFinale::NativeLocalTitle.owned?($PokemonGlobal,o)
    h=MapIDGalarFinaleMount.instance_variable_get(:@host)
    return nil unless h && h.owner_id==o && h.region_key=="GALAR" && MapIDGalarFinale.complete?(:battle_tower_reopen) && MapIDGalarFinale.complete?(:type_null_gift)
    s=h.saved_state;r=s && s[:receipts] && s[:receipts][:type_null_gift]
    return nil unless r.is_a?(Hash)&&r[:owner]==o&&r[:kind]==:gift&&r[:action]==:type_null_gift&&r[:role]==:rose_reception&&r[:native]==true&&r[:result]==:received&&r[:gift_key]=="TYPENULL"&&r[:granted_delta]==1&&r[:individual].is_a?(String)&&r[:individual].start_with?("#{o}:")
    [o,r[:individual]].freeze
  end
  def pending?
    p=proof;return false unless p
    old=$PokemonGlobal.instance_variable_get(KEY)
    # Existing unknown/foreign/partial schema fails closed; no reset farming.
    old.nil? && valid_items?
  end
  def contact?(interpreter,eid)
    return false unless $game_map && $game_map.map_id==MAP && eid==EID && interpreter.equal?(pbMapInterpreter) && interpreter.instance_variable_get(:@event_id)==EID
    g=MapIDGalarFinaleMount.group(MAP,EID);e=$game_map.events[EID]
    g && g[:keys]==[:type_null_gift] && g[:xy]==POS && e && e.instance_variable_get(:@mapid_galar_finale_owned) && [e.x,e.y]==POS && [$game_player.x,$game_player.y]==FRONT && $game_player.direction==8
  end
  def grant!
    p=proof;return false unless p && pending?
    before=IDS.to_h{|id|[id,$bag.quantity(id)]}
    # Existing discs count as already available, no duplicate copies just to
    # migrate the same owner. If missing, grant one; failing capacity rolls back.
    missing=IDS.select{|id|before[id]<1}
    return false unless missing.all?{|id|$bag.can_add?(id,1)}
    added=[]
    begin
      missing.each do |id|
        ok=$bag.add(id,1);added<<id if $bag.quantity(id)==before[id]+1
        raise "memory bag add refused" unless ok && $bag.quantity(id)==before[id]+1
      end
      raise "owner changed" unless proof==p && $PokemonGlobal.instance_variable_get(KEY).nil?
      raise "memory grant failed" unless IDS.all?{|id|$bag.quantity(id)==[before[id],1].max}
      receipt={schema:1,owner:p[0],gift_individual:p[1],granted:added.dup.freeze,existing:(IDS-added).freeze}.freeze
      $PokemonGlobal.instance_variable_set(KEY,receipt)
      true
    rescue StandardError
      added.reverse_each{|id|raise "memory rollback refused #{id}" unless $bag.remove(id,1)&&$bag.quantity(id)==before[id]}
      false
    end
  end
  module Hook
    def eligible?(key)
      return true if key==:type_null_gift && MapIDGalarTypeNullMemories.pending?
      super
    end
    def dispatch(interpreter,eid)
      m=MapIDGalarTypeNullMemories
      return super unless m.contact?(interpreter,eid)
      if !MapIDGalarFinale.complete?(:type_null_gift)
        # Only the existing actual gift controller may grant the Pokemon.
        result=super
        if result==:advanced && m.pending?
          if m.grant!
            pbMessage("Voce recebeu as Memories de Type: Null.".dup)
            inject($game_map,m::MAP)
          else
            pbMessage("Fale comigo novamente para receber as Memories.".dup)
            inject($game_map,m::MAP)
          end
        end
        return result
      end
      return :locked unless m.pending?
      return :retry unless m.grant!
      pbMessage("Voce recebeu as Memories de Type: Null.".dup)
      inject($game_map,m::MAP)
      :advanced
    end
  end
  def install!
    return false unless sources_ok? && valid_items? && defined?(MapIDGalarFinaleMount) && MapIDGalarFinaleMount.respond_to?(:dispatch) && MapIDGalarFinaleMount.respond_to?(:eligible?)
    MapIDGalarFinaleMount.singleton_class.prepend(Hook) unless MapIDGalarFinaleMount.singleton_class.ancestors.include?(Hook)
    true
  end
end
