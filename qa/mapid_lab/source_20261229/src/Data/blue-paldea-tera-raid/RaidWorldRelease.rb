# Tera Raid world integration V4: V3 audit + exact stored capture form, no persistent force.
# Diagnostic-only component names/counts and Dex ivar keys; no save data logged.
# Inactive until a verified combat bridge is supplied; REPLACE V1, do not load both.
# No automatic event, item, badge, story state, save, or victory is created on load.
module MapIDPaldeaRaidWorld
  STORE=:@blue_paldea_tera_raids_registry_v1
  class WorldError < StandardError; end
  def self.copy(value); Marshal.load(Marshal.dump(value)); end
  def self.event_name(id); "Paldea: Tera Raid #{id}"; end
  def self.need(ok,message); raise WorldError,message unless ok; end

  module Primitive
    def self.valid?(value,depth=0)
      return false if depth>20
      return true if value.nil? || value==true || value==false ||
        value.is_a?(Integer) || value.is_a?(Symbol) || value.is_a?(String)
      if value.is_a?(Array)
        value.length<=10000 && value.all?{|v| valid?(v,depth+1)}
      elsif value.is_a?(Hash)
        value.length<=10000 && value.all?{|k,v| valid?(k,depth+1)&&valid?(v,depth+1)}
      else
        false
      end
    end
  end

  module Gate
    def self.open?(world,bag)
      return false unless world && world.equal?($PokemonGlobal) && bag && bag.equal?($bag)
      s=world.blue_regions
      return false unless s.is_a?(Hash) && s["version"]==1 && s["current"]=="PALDEA"
      return false unless defined?(GameData::Item) && GameData::Item.exists?(:TERAORB)
      orb=GameData::Item.get(:TERAORB)
      orb.id==:TERAORB && orb.is_key_item? && orb.has_flag?("TeraOrb") && bag.has?(:TERAORB)==true
    rescue StandardError
      false
    end
  end

  module Progress
    def self.read(world)
      return nil unless defined?(PaldeaAreaZeroFinale) && defined?(PaldeaVictoryRoad)
      edition=PaldeaAreaZeroFinale.opening_edition(world)
      version={Scarlet:"scarlet",Violet:"violet"}[edition]
      return nil unless version
      badges=PaldeaVictoryRoad.badges(world)
      return nil unless badges.is_a?(Array) && badges.uniq==badges &&
        (badges-PaldeaVictoryRoad::GYMS.keys).empty? && badges.length.between?(0,8)
      # Area Zero's real return/credits receipt, independently corroborated
      # by the native expansion-gate projection. A mere League win is NOT credits.
      facts=PaldeaOpeningStarter.current_state(world)
      credits=defined?(PaldeaExpansionGate) &&
        PaldeaExpansionGate.respond_to?(:base_ending?) &&
        facts[PaldeaAreaZeroFinale::ENDING]==true &&
        PaldeaExpansionGate.base_ending?(world)==true
      ace=credits && defined?(PaldeaAcademyAceTournament) &&
        PaldeaAcademyAceTournament.mochi_prerequisite?(world)==true
      {version:version,badges:badges.length,credits:!!credits,ace_tournament:!!ace}.freeze
    rescue StandardError
      nil
    end
  end

  module NativeLP
    def self.prepare(world,amount)
      MapIDPaldeaRaidWorld.need(amount.is_a?(Integer)&&amount>=0,"Invalid native LP")
      MapIDPaldeaRaidWorld.need(defined?(PaldeaOpeningLosPlatos)&&defined?(PaldeaOpeningStarter),"No native Paldea LP store")
      facts=PaldeaOpeningStarter.current_state(world)
      purse=PaldeaOpeningLosPlatos.wallet(facts)
      MapIDPaldeaRaidWorld.need(purse.is_a?(Array)&&purse[0].is_a?(Integer)&&purse[0]>=0,"Invalid native LP purse")
      key=PaldeaOpeningLosPlatos::WALLET
      # Keep ALL existing story/material/quest fields; never touch money.
      [facts,facts.merge(key=>purse[0]+amount).freeze]
    end
  end

  # Real native storage/DEX adapter. A Pokemon may enter this code ONLY
  # after the configured combat bridge has authenticated the completed raid
  # and the specific capture candidate (see Coordinator#resolve).
  class NativeCapture
    def self.dex_snapshot(dex)
      MapIDPaldeaRaidWorld.need(dex && dex.instance_variables.all?{|k|Primitive.valid?(dex.instance_variable_get(k))},
        "Unsupported native Dex snapshot")
      dex.instance_variables.to_h{|k|[k,MapIDPaldeaRaidWorld.copy(dex.instance_variable_get(k))]}
    end
    def self.restore_dex(dex,values)
      (dex.instance_variables-values.keys).each{|k|dex.remove_instance_variable(k)}
      values.each{|k,v|dex.instance_variable_set(k,MapIDPaldeaRaidWorld.copy(v))}
    end
    # Capture bridges must build an unstored Pokemon. Verify their callback
    # did not grant items, mutate ordinary party or Dex, or deposit in a PC.
    def self.baseline(player,storage)
      slots=[]
      if storage
        MapIDPaldeaRaidWorld.need(storage.respond_to?(:maxBoxes)&&storage.respond_to?(:maxPokemon),"Native PC audit unavailable")
        boxes=storage.maxBoxes
        MapIDPaldeaRaidWorld.need(boxes.is_a?(Integer)&&boxes.between?(1,200),"Invalid PC box count")
        boxes.times do |b|
          count=storage.maxPokemon(b)
          MapIDPaldeaRaidWorld.need(count.is_a?(Integer)&&count.between?(1,100),"Invalid PC box size")
          count.times{|i|slots << [b,i,storage[b,i]]}
        end
      end
      party=player.party;dex=player.pokedex
      {player:player,party:party,party_before:party.dup,dex:dex,dex_before:dex_snapshot(dex),storage:storage,slots:slots,
       party_ivar:player.instance_variable_defined?(:@party)&&player.instance_variable_get(:@party).equal?(party),
       dex_ivar:player.instance_variable_defined?(:@pokedex)&&player.instance_variable_get(:@pokedex).equal?(dex)}
    end
    # Only names of native Dex ivars (not contents, species or form values).
    def self.dex_diagnostics(dex,before=nil)
      out={}
      return {"dex_missing"=>true} unless dex
      keys=dex.instance_variables
      unsupported=[];unreadable=[];changed=[]
      added=before ? keys-before.keys : []
      removed=before ? before.keys-keys : []
      keys.each do |k|
        begin
          value=dex.instance_variable_get(k)
          unless Primitive.valid?(value)
            unsupported<<k.to_s
            next
          end
          bytes=Marshal.dump(value)
          changed<<k.to_s if before && before.key?(k) && bytes!=Marshal.dump(before[k])
        rescue StandardError
          unreadable<<k.to_s
        end
      end
      out["dex_added_keys"]=added.map(&:to_s).sort unless added.empty?
      out["dex_removed_keys"]=removed.map(&:to_s).sort unless removed.empty?
      out["dex_changed_keys"]=changed.sort unless changed.empty?
      out["dex_unsupported_keys"]=unsupported.sort unless unsupported.empty?
      out["dex_unreadable_keys"]=unreadable.sort unless unreadable.empty?
      out
    rescue StandardError
      {"dex_audit_unavailable"=>true}
    end
    def self.diagnostics(b,player,storage)
      out={}
      current_party=player.party
      out["party_array_identity_changed"]=true unless current_party.equal?(b[:party])
      if current_party.is_a?(Array)
        old=b[:party_before]
        n=[current_party.length,old.length].max
        refs=(0...n).count{|i| i>=current_party.length||i>=old.length||!current_party[i].equal?(old[i])}
        out["party_ref_changes"]=refs if refs>0
      else
        out["party_shape_changed"]=true
      end
      current_dex=player.pokedex
      out["dex_identity_changed"]=true unless current_dex.equal?(b[:dex])
      out.merge!(dex_diagnostics(current_dex,b[:dex_before]))
      if !storage.equal?(b[:storage])
        out["pc_storage_identity_changed"]=true
      elsif storage
        refs=b[:slots].count{|box,i,p|!storage[box,i].equal?(p)}
        out["pc_slot_ref_changes"]=refs if refs>0
      end
      out
    rescue StandardError
      (out||{}).merge("native_capture_audit_unavailable"=>true)
    end
    def self.unchanged?(b)
      diagnostics(b,b[:player],b[:storage]).empty?
    end
    def self.restore_baseline(b)
      player=b.fetch(:player)
      changes=diagnostics(b,player,b[:storage])
      if !player.party.equal?(b[:party])
        if b[:party_ivar]
          player.instance_variable_set(:@party,b[:party])
        elsif player.respond_to?(:party=)
          player.party=b[:party]
        end
        MapIDPaldeaRaidWorld.need(player.party.equal?(b[:party]),"Native party reference restore failed")
      end
      b[:party].replace(b[:party_before]) if changes["native_capture_audit_unavailable"]||changes.keys.any?{|k|k.start_with?("party_")}
      if !player.pokedex.equal?(b[:dex])
        if b[:dex_ivar]
          player.instance_variable_set(:@pokedex,b[:dex])
        elsif player.respond_to?(:pokedex=)
          player.pokedex=b[:dex]
        end
        MapIDPaldeaRaidWorld.need(player.pokedex.equal?(b[:dex]),"Native Dex reference restore failed")
      end
      restore_dex(b[:dex],b[:dex_before]) if changes.keys.any?{|k|k.start_with?("dex_")} || changes["native_capture_audit_unavailable"]
      b[:slots].each{|box,i,p|b[:storage][box,i]=p unless b[:storage][box,i].equal?(p)}
      MapIDPaldeaRaidWorld.need(unchanged?(b),"Native capture baseline restore not exact")
    end
    def self.prepare(mon,ball,profile,mapped,bag,player,storage)
      MapIDPaldeaRaidWorld.need(defined?(Pokemon)&&mon.is_a?(Pokemon),"Missing native Pokemon capture")
      species=mapped.fetch(:species)
      expected_species,expected_form=species.is_a?(Array) ? species : [species,0]
      # Native Pokemon#form may run MultipleForms.getForm, mutate the stored
      # form and register the live Dex outside battle/storage. Validate the
      # actual stored raid form via form_simple without invoking that getter.
      # forced_form is a persisted Pokemon ivar; a captured Pokemon must NEVER
      # retain the ephemeral raid battle override (even forced_form == 0).
      MapIDPaldeaRaidWorld.need(mon.respond_to?(:form_simple)&&mon.respond_to?(:forced_form)&&
        mon.forced_form.nil?,"Captured Pokemon retains forced raid form or native form API unavailable")
      MapIDPaldeaRaidWorld.need(mon.species==expected_species && mon.form_simple==expected_form &&
        mon.level==profile.fetch("capture_level") && mon.tera_type==mapped.fetch(:tera_type),
        "Captured Pokemon does not match the raid's native profile")
      MapIDPaldeaRaidWorld.need(mon.respond_to?(:owner)&&mon.owner && mon.owner.id==player.id &&
        mon.respond_to?(:poke_ball)&&mon.poke_ball==ball && mon.hp>0,"Capture owner/ball/HP mismatch")
      b=GameData::Item.try_get(ball)
      MapIDPaldeaRaidWorld.need(b && b.id==ball && b.is_poke_ball?,"Invalid capture ball")
      qty=bag.quantity(ball)
      MapIDPaldeaRaidWorld.need(qty.is_a?(Integer)&&qty>0 && bag.remove_all(ball,1) &&
        bag.quantity(ball)==qty-1,"A real Pokeball is required")
      party=player.party
      MapIDPaldeaRaidWorld.need(party.is_a?(Array)&&!party.any?{|p|p.equal?(mon)},"Capture already in party")
      slot=nil
      if party.length>=Settings::MAX_PARTY_SIZE
        MapIDPaldeaRaidWorld.need(storage && defined?(BlueRegionTravel),"Native PC unavailable")
        slot=BlueRegionTravel.free_storage_slots(1).first
        MapIDPaldeaRaidWorld.need(slot && storage[slot[0],slot[1]].nil?,"Party and PC are full")
      end
      dex=player.pokedex
      MapIDPaldeaRaidWorld.need(dex && [:register,:set_owned,:owned?].all?{|m|dex.respond_to?(m)},"Native Dex API unavailable")
      # Reject unknown Dex representations rather than damaging another plugin.
      dex_state=dex_snapshot(dex)
      {mon:mon,party:party,party_before:party.dup,slot:slot,storage:storage,dex:dex,dex_before:dex_state}
    end

    def self.commit(plan)
      return true unless plan
      party,mon,slot,storage,dex=plan.values_at(:party,:mon,:slot,:storage,:dex)
      MapIDPaldeaRaidWorld.need(party==plan[:party_before],"Party changed before capture")
      if slot
        MapIDPaldeaRaidWorld.need(storage[slot[0],slot[1]].nil?,"PC slot occupied before capture")
        storage[slot[0],slot[1]]=mon
        MapIDPaldeaRaidWorld.need(storage[slot[0],slot[1]].equal?(mon),"Native PC did not store capture")
      else
        party << mon
        MapIDPaldeaRaidWorld.need(party.last.equal?(mon),"Native party did not store capture")
      end
      dex.register(mon)
      dex.set_owned(mon.species)
      MapIDPaldeaRaidWorld.need(dex.owned?(mon.species),"Native Dex did not record capture")
      true
    end

    def self.rollback(plan)
      return unless plan
      party,mon,slot,storage,dex=plan.values_at(:party,:mon,:slot,:storage,:dex)
      if slot
        storage[slot[0],slot[1]]=nil if storage[slot[0],slot[1]].equal?(mon)
      else
        party.replace(plan[:party_before])
      end
      restore_dex(dex,plan[:dex_before])
      nil
    end
  end


  # Captures original actual bag/registry BEFORE any bridge result check,
  # reward ledger or bag clone, plus complete native capture containers
  # before capture preparation. Only process-local QA diagnostic metadata.
  class TransactionAudit
    def initialize(world,player,bag,storage,full_capture:)
      @world,@player,@bag,@storage=world,player,bag,storage
      @pockets=bag.pockets;@registered=bag.registered_items
      @pocket_values=MapIDPaldeaRaidWorld.copy(@pockets)
      @registered_values=MapIDPaldeaRaidWorld.copy(@registered)
      @registry_exists=world.instance_variable_defined?(STORE)
      @registry_ref=world.instance_variable_get(STORE)
      @registry_copy=MapIDPaldeaRaidWorld.copy(@registry_ref)
      @registry_bytes=Marshal.dump(@registry_ref)
      @native=full_capture ? NativeCapture.baseline(player,storage) : nil
    end
    def same_live?
      @world.equal?($PokemonGlobal)&&@player.equal?($player)&&@bag.equal?($bag)&&@storage.equal?($PokemonStorage)
    end
    def changes
      out={}
      out["world_identity_changed"]=true unless @world.equal?($PokemonGlobal)
      out["player_identity_changed"]=true unless @player.equal?($player)
      out["bag_identity_changed"]=true unless @bag.equal?($bag)
      out["pc_storage_identity_changed"]=true unless @storage.equal?($PokemonStorage)
      # Do not inspect another live save if identity was replaced.
      return out unless out.empty?
      out["bag_pockets_identity_changed"]=true unless @bag.pockets.equal?(@pockets)
      out["bag_registered_identity_changed"]=true unless @bag.registered_items.equal?(@registered)
      out["bag_pockets_content_changed"]=true unless @bag.pockets==@pocket_values
      out["bag_registered_content_changed"]=true unless @bag.registered_items==@registered_values
      now=@world.instance_variable_get(STORE)
      out["registry_presence_changed"]=true unless @world.instance_variable_defined?(STORE)==@registry_exists
      out["registry_identity_changed"]=true unless now.equal?(@registry_ref)
      out["registry_content_changed"]=true unless now==@registry_copy
      if Primitive.valid?(now)
        out["registry_serialized_changed"]=true unless Marshal.dump(now)==@registry_bytes
      else
        out["registry_unsupported_shape"]=true
      end
      out.merge!(NativeCapture.diagnostics(@native,@player,@storage)) if @native
      out
    rescue StandardError
      (out||{}).merge("transaction_audit_unavailable"=>true)
    end
    def restore_bag_vector(getter,ivar,ref,values)
      current=@bag.public_send(getter)
      unless current.equal?(ref)
        MapIDPaldeaRaidWorld.need(@bag.instance_variable_defined?(ivar)&&@bag.instance_variable_get(ivar).equal?(current),
          "Native bag vector reference restore unavailable")
        @bag.instance_variable_set(ivar,ref)
      end
      ref.replace(MapIDPaldeaRaidWorld.copy(values))
      MapIDPaldeaRaidWorld.need(@bag.public_send(getter).equal?(ref)&&ref==values,"Native bag vector restore failed")
    end
    def restore_registry
      if @registry_exists
        if @registry_ref.is_a?(Hash)&&!@registry_ref.frozen?
          @registry_ref.replace(MapIDPaldeaRaidWorld.copy(@registry_copy)) unless @registry_ref==@registry_copy&&Marshal.dump(@registry_ref)==@registry_bytes
          @world.instance_variable_set(STORE,@registry_ref)
        else
          MapIDPaldeaRaidWorld.need(@registry_ref==@registry_copy,"Original frozen registry changed unexpectedly")
          @world.instance_variable_set(STORE,@registry_ref)
        end
      elsif @world.instance_variable_defined?(STORE)
        @world.remove_instance_variable(STORE)
      end
    end
    def rollback!
      return "different_live_objects" unless same_live?
      delta=changes
      force=delta["transaction_audit_unavailable"]
      restore_bag_vector(:pockets,:@pockets,@pockets,@pocket_values) if force||delta.keys.any?{|k|k.start_with?("bag_pockets")}
      restore_bag_vector(:registered_items,:@registered_items,@registered,@registered_values) if force||delta.keys.any?{|k|k.start_with?("bag_registered")}
      restore_registry if force||delta.keys.any?{|k|k.start_with?("registry_")}
      NativeCapture.restore_baseline(@native) if @native && (force||!NativeCapture.unchanged?(@native))
      MapIDPaldeaRaidWorld.need(changes.empty?,"Native transaction rollback did not restore exact baseline")
      "restored"
    end
  end

  class Coordinator
    # combat is a real bridge, not a victory bool or mock. It must own the
    # session, verify its completed native result, and separately authenticate
    # a caught Pokemon before native storage. No production auto-install here.
    COMBAT_METHODS=[:authorized?,:open_session,:verify_result,:capture_candidate,:verify_capture,:cancel_session].freeze
    def initialize(catalog:,registry:,mapping:,anchors:,active_count:,combat:,authorized_anchors:false,day:-> { Time.now.strftime("%Y-%m-%d") })
      @catalog,@registry,@mapping,@anchors,@active_count,@combat,@day=
        catalog,registry,mapping,MapIDPaldeaRaidWorld.copy(anchors).freeze,active_count,combat,day
      @approved_anchors=authorized_anchors.equal?(true)
      @approved_anchor_index=@anchors.to_h{|a|[a.fetch("id"),a.values_at("map_id","x","y").freeze]}.freeze
      @preview_cache=nil
      @pending=nil
      @terminal_cleanup=nil
      @last_cleanup_error=nil
      @busy=false
    end
    def ready?
      @approved_anchors && @combat && COMBAT_METHODS.all?{|m|@combat.respond_to?(m)} && @combat.authorized? ==true
    rescue StandardError
      false
    end
    def raw(world)
      x=world.instance_variable_get(STORE)
      MapIDPaldeaRaidWorld.need(x.nil? || (x.is_a?(Hash)&&Primitive.valid?(x)), "Invalid raid registry save")
      x
    end
    EMPTY_VISIBLE=[].freeze
    # Never serialized: this memo belongs only to the live Coordinator.
    # The native registry remains the sole authority for validation,
    # seed generation, LP/clear receipts and persistent idempotence.
    def invalidate_preview!
      @preview_cache=nil
    end
    def snapshot
      w=$PokemonGlobal;bag=$bag;player=$player
      unless ready? && Gate.open?(w,bag) && player
        invalidate_preview!
        return nil
      end
      p=Progress.read(w)
      unless p
        invalidate_preview!
        return nil
      end
      seed=player.id
      MapIDPaldeaRaidWorld.need(seed.is_a?(Integer)&&seed.between?(0,0xffffffff),"Invalid native save seed")
      state=raw(w)
      raw_day=@day.call
      day=raw_day.is_a?(String) ? raw_day.dup.freeze : raw_day
      # Actual world/bag/player/region identity references prevent a later
      # Continue from reusing an older object's process-local result.
      # A changed registry object OR in-place mutation invalidates. Hash is
      # only a cheap ephemeral key; structural equality prevents collisions
      # from showing a stale clear or LP state. Never use it as a receipt ID.
      progress_key=p.values_at(:version,:badges,:credits,:ace_tournament).map{|v|v.is_a?(String) ? v.dup.freeze : v}.freeze
      signature=[day.is_a?(String) ? day.dup.freeze : day,seed,progress_key,
        w.blue_regions.object_id,state&&state.object_id,state&&state.hash].freeze
      memo=@preview_cache
      if memo&&memo[:world].equal?(w)&&memo[:bag].equal?(bag)&&memo[:player].equal?(player)&&
        memo[:region].equal?(w.blue_regions)&&memo[:signature]==signature&&memo[:raw_copy]==state
        return memo[:snapshot]
      end
      selected=@registry.preview(day:day,save_seed:seed,anchors:@anchors,active_count:@active_count,
        version:p[:version],badges:p[:badges],credits:p[:credits],ace_tournament:p[:ace_tournament],
        state:state && MapIDPaldeaRaidWorld.copy(state))
      MapIDPaldeaRaidWorld.need(selected.fetch("dens").all?{|d|@approved_anchor_index[d.fetch("id")]==d.values_at("map_id","x","y")},
        "Saved den no longer matches an approved anchor")
      # Exactly one native registry validation per new snapshot, then immutable
      # map-filtered views. Do not re-roll/revalidate every TownMap or binder poll.
      rows=@registry.active(selected,map_id:nil)
      MapIDPaldeaRaidWorld.need(selected.frozen?&&rows.frozen?&&rows.all?(&:frozen?),
        "Raid registry returned mutable preview")
      views=rows.group_by{|row|row.fetch("map_id")}
      views.each_value(&:freeze)
      @preview_cache={world:w,bag:bag,player:player,region:w.blue_regions,signature:signature,
        raw_copy:state&&MapIDPaldeaRaidWorld.copy(state),snapshot:selected,all:rows,views:views.freeze}.freeze
      selected
    rescue StandardError
      invalidate_preview!
      raise
    end
    def cached_active(state,map_id=nil)
      memo=@preview_cache
      return @registry.active(state,map_id:map_id) unless memo&&memo[:snapshot].equal?(state)
      return memo[:all] unless map_id
      memo[:views].fetch(map_id,EMPTY_VISIBLE)
    end
    attr_reader :last_error
    def visible(map_id=nil)
      @last_error=nil
      s=snapshot
      s ? cached_active(s,map_id) : EMPTY_VISIBLE
    rescue StandardError => e
      invalidate_preview!
      @last_error=e.message
      EMPTY_VISIBLE
    end
    def owner?(den,event_id,event)
      map=$game_map;hero=$game_player
      return false unless map && hero && event && event_id.is_a?(Integer)&&event_id>0 &&
        map.map_id==den.fetch("map_id") && map.events[event_id].equal?(event) &&
        [event.x,event.y]==[den.fetch("x"),den.fetch("y")] &&
        event.name==MapIDPaldeaRaidWorld.event_name(den.fetch("id"))
      delta={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}[hero.direction]
      delta && [hero.x+delta[0],hero.y+delta[1]]==[event.x,event.y]
    end
    def owned_snapshot(den_id,event_id,event)
      state=snapshot
      return nil unless state
      den=cached_active(state,$game_map.map_id).find{|r|r.fetch("id")==den_id && !r.fetch("cleared")}
      return nil unless den && owner?(den,event_id,event)
      [state,den]
    end
    def restore_ivar(obj,key,existed,value)
      if existed
        obj.instance_variable_set(key,value)
      elsif obj.instance_variable_defined?(key)
        obj.remove_instance_variable(key)
      end
    end
    def claim_access(den_id,event_id,event)
      return [:busy,nil] if @busy || @pending
      pair=owned_snapshot(den_id,event_id,event)
      return [:locked,nil] unless pair
      state,den=pair
      @busy=true
      begin
        world=$PokemonGlobal
        old=raw(world); existed=world.instance_variable_defined?(STORE)
        next_state,receipt=@registry.claim_access(state,day:state.fetch("day"),den_id:den_id)
        return [:already_claimed,nil] unless receipt
        MapIDPaldeaRaidWorld.need(Primitive.valid?(next_state) && receipt["den_id"]==den_id &&
          receipt["day"]==state.fetch("day"),"Invalid registry LP receipt")
        before,after=NativeLP.prepare(world,receipt.fetch("lp"))
        key=PaldeaOpeningStarter::STORE
        old_story=world.instance_variable_get(key)
        story_exists=world.instance_variable_defined?(key)
        MapIDPaldeaRaidWorld.need(world.equal?($PokemonGlobal)&&Gate.open?(world,$bag)&&
          owner?(den,event_id,event)&&raw(world)==old && PaldeaOpeningStarter.current_state(world)==before,
          "Stale LP transaction")
        begin
          world.instance_variable_set(key,after)
          world.instance_variable_set(STORE,MapIDPaldeaRaidWorld.copy(next_state))
        rescue StandardError
          restore_ivar(world,key,story_exists,old_story)
          restore_ivar(world,STORE,existed,old)
          raise
        end
        invalidate_preview!
        [:claimed,receipt]
      ensure
        @busy=false
      end
    end
    def verify_native_profile(profile,mapped)
      species=mapped.fetch(:species)
      sp,form=species.is_a?(Array) ? species : [species,0]
      MapIDPaldeaRaidWorld.need(defined?(GameData::Species)&&GameData::Species.exists?(sp)&&
        GameData::Species.get_species_form(sp,form).form==form,"Unverified native raid species/form")
      MapIDPaldeaRaidWorld.need(mapped.fetch(:moves).all?{|id|GameData::Move.exists?(id)}&&
        GameData::Type.exists?(mapped.fetch(:tera_type)),"Unverified native raid moves/type")
      mapped.fetch(:actions).each do |a|
        next unless a.fetch("kind")=="move"
        MapIDPaldeaRaidWorld.need(a["native_move"]&&GameData::Move.exists?(a["native_move"]),"Unresolved native extra raid move")
      end
      true
    end
    # Native raids select a real non-egg Pokemon from party OR box. A fainted
    # original is legal; the battle bridge heals its selected clone. This
    # guard never heals/moves/grants any Pokemon. Selection identity is the
    # audited bridge's responsibility.
    def selectable_pokemon?(mon)
      defined?(Pokemon)&&mon.is_a?(Pokemon)&&mon.respond_to?(:egg?)&&!mon.egg?
    end
    def any_selectable?
      return false unless $player && $player.party.is_a?(Array)
      return true if $player.party.any?{|mon|selectable_pokemon?(mon)}
      storage=$PokemonStorage
      return false unless storage&&storage.respond_to?(:maxBoxes)&&storage.respond_to?(:maxPokemon)
      boxes=storage.maxBoxes
      return false unless boxes.is_a?(Integer)&&boxes.between?(1,200)
      boxes.times do |box|
        count=storage.maxPokemon(box)
        return false unless count.is_a?(Integer)&&count.between?(1,100)
        count.times{|i|return true if selectable_pokemon?(storage[box,i])}
      end
      false
    rescue StandardError
      false
    end
    # Terminal cleanup is NOT part of the reward transaction: once clear or
    # loss is genuinely concluded it must release the bridge handle, but a
    # cleanup exception cannot revoke committed rewards or replay the raid.
    attr_reader :last_cleanup_error
    def reap_terminal_cleanup
      t=@terminal_cleanup
      return true unless t
      begin
        result=@combat.cancel_session(handle:t[:handle],token:t[:token])
        MapIDPaldeaRaidWorld.need(result!=false,"Native terminal session cleanup refused")
        @terminal_cleanup=nil
        @last_cleanup_error=nil
        true
      rescue StandardError=>e
        @last_cleanup_error=e.message
        begin;warn("PALDEA_RAID_TERMINAL_CLEANUP_PENDING: #{e.message}");rescue StandardError;end
        false
      end
    end
    def finish_session(p)
      @pending=nil
      @terminal_cleanup={handle:p.fetch(:handle),token:p.fetch(:token)}.freeze
      reap_terminal_cleanup
      nil
    end
    # Caller enters from the actual crystal interaction, only after consent.
    # Returns the opaque native session; not a reward authorization itself.
    def begin_raid(den_id,event_id,event)
      return nil if @busy || @pending
      return nil unless Gate.open?($PokemonGlobal,$bag)&&reap_terminal_cleanup&&ready?&&any_selectable?
      pair=owned_snapshot(den_id,event_id,event)
      return nil unless pair
      claim_access(den_id,event_id,event)
      pair=owned_snapshot(den_id,event_id,event)
      return nil unless pair
      state,den=pair
      @busy=true
      begin
        world=$PokemonGlobal
        MapIDPaldeaRaidWorld.need(raw(world)==state,"Raid state changed before battle")
        profile=@catalog.profile(den.fetch("encounter_id"))
        mapped=@mapping.profile(profile,tera_id:den.fetch("tera_type_id"))
        verify_native_profile(profile,mapped)
        token=Object.new.freeze
        handle=@combat.open_session(token:token,den:den,profile:profile,mapped:mapped,player:$player)
        return nil unless handle
        @pending={token:token,handle:handle,world:world,player:$player,bag:$bag,storage:$PokemonStorage,
          state:state,den:den,event_id:event_id,event:event,profile:profile,mapped:mapped,
          ace:Progress.read(world).fetch(:ace_tournament)}.freeze
        {token:token,handle:handle}.freeze
      ensure
        @busy=false
      end
    end
    def abandon(token)
      p=@pending
      return false unless p && p[:token].equal?(token) && !@busy
      result=@combat.cancel_session(handle:p[:handle],token:token)
      return false if result==false
      @pending=nil
      true
    end
    def stage_rewards(bag,receipt)
      rows=@mapping.ledger(receipt.fetch("ledger"))
      stage=MapIDPaldeaRaidWorld.copy(bag)
      MapIDPaldeaRaidWorld.need(!stage.equal?(bag)&&!stage.pockets.equal?(bag.pockets)&&
        !stage.registered_items.equal?(bag.registered_items),"Reward bag clone shares live vectors")
      sums={}
      rows.each do |row|
        item=row.fetch("native_item"); q=row.fetch("quantity"); d=GameData::Item.try_get(item)
        MapIDPaldeaRaidWorld.need(item.is_a?(Symbol)&&d&&d.id==item&&q.is_a?(Integer)&&q>0,
          "Unmapped or invalid raid reward")
        # Never reward the Orb or an unrelated key-item through raids.
        MapIDPaldeaRaidWorld.need(item!=:TERAORB && !d.is_key_item?,"Raid attempted to award a key item")
        sums[item]=(sums[item]||0)+q
      end
      sums.each do |item,qty|
        before=stage.quantity(item)
        MapIDPaldeaRaidWorld.need(stage.add_all(item,qty) && stage.quantity(item)==before+qty,
          "Insufficient bag space for all raid rewards")
      end
      stage
    end
    # Diagnostic fields contain only safe component names, counts, and Dex
    # instance variable names: never player/item/Pokemon values or save bytes.
    attr_reader :last_capture_error
    def safe_capture_diagnostic(stage,changes,error:nil,rollback:nil)
      @last_capture_error={stage:stage.to_s,changes:MapIDPaldeaRaidWorld.copy(changes),
        error_class:error&&error.class.to_s,rollback:rollback}.freeze
      begin
        warn("PALDEA_RAID_CAPTURE_AUDIT #{@last_capture_error.inspect}")
      rescue StandardError
      end
      nil
    end
    def assert_clean(audit)
      delta=audit.changes
      MapIDPaldeaRaidWorld.need(delta.empty?,"Capture bridge wrote before commit")
      true
    end
    # Resolve exactly one authentic native session. No victory bool accepted.
    # Any failure before commit restores the *pre-staging* baseline and leaves
    # the original native result session retryable. Capture is never granted
    # as a side effect of constructor, form changes, verification or staging.
    def resolve(token,result,ball:nil)
      p=@pending
      return [:locked,nil] unless p && p[:token].equal?(token) && !@busy
      @busy=true
      @last_capture_error=nil
      audit=nil
      stage="owner"
      committed=false
      begin
        world,player,bag,state,den=p.values_at(:world,:player,:bag,:state,:den)
        MapIDPaldeaRaidWorld.need(world.equal?($PokemonGlobal)&&player.equal?($player)&&bag.equal?($bag)&&p[:storage].equal?($PokemonStorage)&&
          Gate.open?(world,bag)&&owner?(den,p[:event_id],p[:event])&&raw(world)==state,
          "Raid owner, save or crystal changed")
        stage="baseline"
        audit=TransactionAudit.new(world,player,bag,p[:storage],full_capture:!ball.nil?)
        stage="after_verify_result"
        verdict=@combat.verify_result(handle:p[:handle],token:token,result:result,den:den)
        assert_clean(audit)
        if verdict==:loss
          finish_session(p)
          return [:lost,nil]
        end
        MapIDPaldeaRaidWorld.need(verdict==:victory,"Unverified native raid victory")
        # Use the authenticated battle's ORIGINAL day, including rollover.
        stage="after_registry_receipt"
        prog=Progress.read(world)
        MapIDPaldeaRaidWorld.need(prog,"Invalid native Paldea progress")
        next_state,receipt=@registry.mark_clear(state,day:state.fetch("day"),den_id:den.fetch("id"),
          victory:true,post_tournament:p[:ace]&&prog.fetch(:ace_tournament),
          raid_power:0,glimmering_charm:false)
        assert_clean(audit)
        MapIDPaldeaRaidWorld.need(receipt && Primitive.valid?(next_state) &&
          receipt.fetch("den_id")==den.fetch("id") && receipt.fetch("encounter_id")==den.fetch("encounter_id") &&
          receipt.fetch("seed")==den.fetch("seed"),"Invalid or duplicate raid clear receipt")
        # Ball must exist BEFORE rewards; a new reward cannot fund this catch.
        MapIDPaldeaRaidWorld.need(ball.nil? || bag.quantity(ball)>0,"No selected Pokeball in bag")
        # This is BEFORE candidate construction: distinguish a native
        # PokemonBag/add_all clone side-effect from a later Dex/form callback.
        stage="after_stage_rewards"
        staged=stage_rewards(bag,receipt)
        assert_clean(audit)
        capture=nil
        if ball
          stage="after_capture_candidate"
          mon=@combat.capture_candidate(handle:p[:handle],token:token,result:result,den:den,
            profile:p[:profile],mapped:p[:mapped],ball:ball,player:player)
          assert_clean(audit)
          stage="after_verify_capture"
          verified=@combat.verify_capture(handle:p[:handle],token:token,result:result,pokemon:mon,ball:ball)
          assert_clean(audit)
          MapIDPaldeaRaidWorld.need(verified==true,"Unverified native raid capture")
          stage="after_capture_prepare"
          capture=NativeCapture.prepare(mon,ball,p[:profile],p[:mapped],staged,player,p[:storage])
          assert_clean(audit)
        end
        stage="precommit"
        assert_clean(audit)
        MapIDPaldeaRaidWorld.need(audit.same_live?&&Gate.open?(world,bag)&&owner?(den,p[:event_id],p[:event]),
          "Stale raid reward transaction")
        stage="commit"
        bag.pockets.replace(staged.pockets)
        bag.registered_items.replace(staged.registered_items)
        NativeCapture.commit(capture)
        world.instance_variable_set(STORE,MapIDPaldeaRaidWorld.copy(next_state))
        committed=true
        invalidate_preview!
        finish_session(p)
        [:cleared,receipt]
      rescue StandardError=>e
        # A terminal cleanup issue never revokes an already committed receipt.
        # A different live world is never overwritten. All diagnostics refer
        # only to the exact staged/active objects from this transaction.
        changes=if audit
          audit.changes
        elsif stage=="baseline" && ball && p[:player].equal?($player)
          NativeCapture.dex_diagnostics($player.pokedex)
        else
          {}
        end
        rollback=nil
        unless committed
          begin
            rollback=audit ? audit.rollback! : "no_staging"
          rescue StandardError
            rollback="restore_failed"
          end
          invalidate_preview!
        end
        safe_capture_diagnostic(stage,changes,error:e,rollback:rollback) if ball || !changes.empty?
        raise
      ensure
        @busy=false
      end
    end
  end
end
