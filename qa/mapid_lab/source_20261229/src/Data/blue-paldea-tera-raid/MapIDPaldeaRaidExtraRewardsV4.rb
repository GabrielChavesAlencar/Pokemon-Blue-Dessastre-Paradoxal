# Separate original missing Paldea raid rewards and consumable versions of protected legacy items.
# No grant, story progress, crafting, sandwiches, Hyper Training or change to any canonical item.
module MapIDPaldeaRaidExtraRewards
  INVENTORY={795=>["Bottle Cap","BOTTLECAP"],1904=>["Sweet Herba Mystica","SWEETHERBAMYSTICA"],1905=>["Salty Herba Mystica","SALTYHERBAMYSTICA"],1906=>["Sour Herba Mystica","SOURHERBAMYSTICA"],1907=>["Bitter Herba Mystica","BITTERHERBAMYSTICA"],1908=>["Spicy Herba Mystica","SPICYHERBAMYSTICA"]}.freeze
  ALIASES={50=>["Rare Candy",:RARECANDY],51=>["PP Up",:PPUP],1231=>["Lonely Mint",:LONELYMINT],1232=>["Adamant Mint",:ADAMANTMINT],1233=>["Naughty Mint",:NAUGHTYMINT],1234=>["Brave Mint",:BRAVEMINT],1235=>["Bold Mint",:BOLDMINT],1236=>["Impish Mint",:IMPISHMINT],1237=>["Lax Mint",:LAXMINT],1238=>["Relaxed Mint",:RELAXEDMINT],1239=>["Modest Mint",:MODESTMINT],1240=>["Mild Mint",:MILDMINT],1241=>["Rash Mint",:RASHMINT],1242=>["Quiet Mint",:QUIETMINT],1243=>["Calm Mint",:CALMMINT],1244=>["Gentle Mint",:GENTLEMINT],1245=>["Careful Mint",:CAREFULMINT],1246=>["Sassy Mint",:SASSYMINT],1247=>["Timid Mint",:TIMIDMINT],1248=>["Hasty Mint",:HASTYMINT],1249=>["Jolly Mint",:JOLLYMINT],1250=>["Naive Mint",:NAIVEMINT]}.freeze
  ICON_PINS={"Graphics/Items/ADAMANTMINT.png"=>"07fbcd73c7097ee9472bb514c0f758deef33eaa623fc3caf48e730c114690a2d","Graphics/Items/BITTERHERBAMYSTICA.png"=>"2b334d3267158c98d51617d057feab6f0d95a3fb023606652fed326cab82793c","Graphics/Items/BOLDMINT.png"=>"0492464101c7a68be2e8ac02d27460da7b4a891dff2c79d3fbf38ac4b88b9c51","Graphics/Items/BOTTLECAP.png"=>"2fe13fb0c8e47a80b2562e60dea90805e597bfa4b87ff28446f0c2b9ad49f427","Graphics/Items/BRAVEMINT.png"=>"64eda9c6d795c75d3ef42189bf7b8f96ec0774b4097de1722b62de8bd44ce4c7","Graphics/Items/CALMMINT.png"=>"473190ce65eded76c28d06a53ddb11d4eee566b83a4ba63e7d4761bb90655624","Graphics/Items/CAREFULMINT.png"=>"d25c32339ca841cbe83f6f50b3704d8b3da80f727fa2b63a5cdadd0d3e8282b6","Graphics/Items/GENTLEMINT.png"=>"47dfe518f296d4bd7a5f91deef1ddc301162da0a1ae4e839273ae4e99a5c4a54","Graphics/Items/HASTYMINT.png"=>"0530886a3044aeaa61321c72519ab1027874cc58ad5e7309e214c6c2ca518c67","Graphics/Items/IMPISHMINT.png"=>"aee7e0dc18429c84313009760dba50bb6d4634ea052846d320b87b44c871f9f0","Graphics/Items/JOLLYMINT.png"=>"81e79204d2bfe4deaa91dbe5e16dde9cdc4b0d8cc2df1496734377564cfd47cd","Graphics/Items/LAXMINT.png"=>"31877ac78b81316234cc55523fc154cd9bcca6ba8aef5410c20e60809b30a81b","Graphics/Items/LONELYMINT.png"=>"0c699d65f5d1bf3c866791c1bd08c5034abd175bcc8c413d4f6c01668668b508","Graphics/Items/MILDMINT.png"=>"3f42d1269411fc6ba2aec56d198c608ee8cf14c9577e1ffcdbb3f7e4583293f2","Graphics/Items/MODESTMINT.png"=>"0544d43a9e7a953c39560bdb2e1a3e733e0c7e429822914017161e62193fbc39","Graphics/Items/NAIVEMINT.png"=>"804cf2ebe4989f2798e311ec352c20c3ba753ba8c1e084f0c3431367a07c43a6","Graphics/Items/NAUGHTYMINT.png"=>"cbaa588bde7c26d6ef16b0c75cc09fed4b038859839f99504baacfc87680dc81","Graphics/Items/PPUP.png"=>"14ee892e2ad3ffc686f238523198ea9c4ba750b4e05692eaadeb79e526457aa9","Graphics/Items/QUIETMINT.png"=>"cbcbd13db4ad44e85feb5387ab55073881cd28e9fbe261c5f5f8bf8794509719","Graphics/Items/RARECANDY.png"=>"d4db44d0bacf8b64db6d65a07317be9e22df65dad57d4b14482c34ea71042f5a","Graphics/Items/RASHMINT.png"=>"19d4477cd4929df362aea81272da617a8f750b99ec8ed794d2fdb64cfbf61485","Graphics/Items/RELAXEDMINT.png"=>"9e8070ef2ed3bc3acc622ac8270da9fc750e59c1d5831af9f7c25b731f2b256c","Graphics/Items/SALTYHERBAMYSTICA.png"=>"466c256c2cb19ced7ea717484bf42461580e378aa089be44aad4c6d0d65ef401","Graphics/Items/SASSYMINT.png"=>"3513201a36898bd9fbebea5fd1f7719f34e1e18e5c0cdc157e0fb3321accaca4","Graphics/Items/SOURHERBAMYSTICA.png"=>"1591ce469e15bc04413978b89563e2dc6184ed1ae77b395a6ac9e1d51140b699","Graphics/Items/SPICYHERBAMYSTICA.png"=>"04530afde82e5f69e58b6d0c9d7a136f2c48aeb7bb0c63e384953cc135ccf208","Graphics/Items/SWEETHERBAMYSTICA.png"=>"498e98185c9fe58a407d5937cc6a01d06bc3dd10c648703852a73a2ca859bf1d","Graphics/Items/TIMIDMINT.png"=>"425e1593b95f34ed0d38180a31a4dc611fc486b5a7e7d7ebff9562acad6f963e"}.freeze
  ITEM_MAP=INVENTORY.keys.to_h{|id|[id,:"PALDEA_RAID_INVENTORY_#{id}"]}.merge(
    ALIASES.keys.to_h{|id|[id,:"PALDEA_RAID_CONSUMABLE_#{id}"]}).freeze
  REVERSE=ITEM_MAP.invert.freeze
  def self.verify_icons(ids,kind)
    names=ids.map{|id|kind==:inventory ? INVENTORY.fetch(id)[1] : ALIASES.fetch(id)[1].to_s}
    crypto=BlueMapIDKalosStartSeal.crypto
    crypto && names.all?{|n|f="Graphics/Items/#{n}.png";File.file?(f) && !File.symlink?(f) && crypto.sha256(File.binread(f))==ICON_PINS[f]}
  end
  def self.reward_id(id)
    return nil unless id.is_a?(Integer)
    result=ITEM_MAP[id]
    return nil unless result && defined?(GameData::Item) && @bound_ids && @bound_ids.include?(id) &&
      @bound_db.equal?(GameData::Item::DATA) && GameData::Item.try_get(result)
    result
  end
  def self.ready?; @bound_ids && @bound_ids.size==ITEM_MAP.size && @bound_db.equal?(GameData::Item::DATA); end
  def self.inventory_attrs(id,pocket)
    name=INVENTORY.fetch(id)[0]
    desc=id==795 ? "Recompensa para treinamento intensivo. O serviço de Hyper Training ainda não está integrado." :
      "Ingrediente especial de Paldea, reservado para futura compatibilidade com sanduíches."
    flag=id==795 ? "PaldeaRaidHyperTrainingMaterial" : "PaldeaRaidSandwichIngredient"
    {id:ITEM_MAP.fetch(id),real_name:name,real_name_plural:name,pocket:pocket,
      price:0,sell_price:0,bp_price:0,field_use:0,battle_use:0,flags:[flag],
      consumable:true,show_quantity:true,move:nil,real_description:desc}
  end
  def self.alias_attrs(id,donor,pocket)
    name=ALIASES.fetch(id)[0]
    desc=id==51 ? "Aumenta o PP máximo de um movimento, até três vezes." :
      donor.instance_variable_get(:@real_description).to_s
    {id:ITEM_MAP.fetch(id),real_name:"#{name} (Paldea)",real_name_plural:"#{name} (Paldea)",
      pocket:pocket,price:0,sell_price:0,bp_price:0,field_use:1,battle_use:0,
      flags:Array(donor.flags).reject{|f|f.to_s.casecmp?("KeyItem")}.map(&:dup),
      consumable:true,show_quantity:true,move:nil,real_description:desc}
  end
  def self.pp_up(pkmn,qty,scene)
    return false unless qty==1 && pkmn && !pkmn.egg?
    sel=scene.pbChooseMove(pkmn,_INTL("Boost PP of which move?"))
    return false unless sel.is_a?(Integer) && sel>=0
    move=pkmn.moves[sel]
    return false unless move && move.total_pp>1 && move.ppup.between?(0,2)
    move.ppup+=1
    scene.pbDisplay(_INTL("{1}'s maximum PP increased.",move.name))
    true
  end
  def self.handler(id,donor)
    if id==51
      return proc{|_item,qty,pkmn,scene|pp_up(pkmn,qty,scene)}
    end
    source=ItemHandlers::UseOnPokemon[donor]
    return nil unless source.is_a?(Proc)
    # Pass canonical donor identity to its verified handler, but only consume the
    # separate alias through ordinary native bag dispatch. Reject batch use.
    proc{|_item,qty,pkmn,scene|qty==1 && pkmn && !pkmn.egg? && source.call(donor,1,pkmn,scene)}
  end
  module IconSelection
    def icon_filename(value)
      row=try_get(value)
      id=row && MapIDPaldeaRaidExtraRewards::REVERSE[row.id]
      if id && MapIDPaldeaRaidExtraRewards.reward_id(id)
        entry=MapIDPaldeaRaidExtraRewards::INVENTORY[id]
        n=entry ? entry[1] : MapIDPaldeaRaidExtraRewards::ALIASES.fetch(id)[1].to_s
        return "Graphics/Items/#{n}.png"
      end
      super
    end
  end

  def self.refuse!(kind, reason)
    @last_error={} unless @last_error.is_a?(Hash)
    @last_error[kind]=reason.to_s
    warn("MAPID_PALDEA_RAID_EXTRA_REFUSED #{kind}: #{@last_error[kind]}")
    false
  end
  def self.last_error(kind=:aliases)
    @last_error && @last_error[kind]
  end
  def self.bind_group!(kind)
    return refuse!(kind,"GameData::Item undefined") unless defined?(GameData::Item)
    return refuse!(kind,"ItemHandlers undefined") unless defined?(ItemHandlers)
    return refuse!(kind,"PokemonBag undefined") unless defined?(PokemonBag)
    @last_error={} unless @last_error.is_a?(Hash)
    @last_error.delete(kind)
    db=GameData::Item::DATA
    if @bound_db && !@bound_db.equal?(db)
      @bound_db=nil;@bound_ids=nil
    end
    ids=kind==:inventory ? INVENTORY.keys : ALIASES.keys
    return true if @bound_db.equal?(db) && @bound_ids && ids.all?{|i|@bound_ids.include?(i)}
    return refuse!(kind,"native item DATA class #{db.class}") unless db.is_a?(Hash)
    return refuse!(kind,"exact icon verification failed") unless verify_icons(ids,kind)
    collisions=ids.select{|i|db.key?(ITEM_MAP[i])}
    return refuse!(kind,"native record collision #{collisions.inspect}") unless collisions.empty?
    table_names=%i[UseFromBag UseInField UseOnPokemon UseOnPokemonMaximum CanUseInBattle UseInBattle BattleUseOnBattler BattleUseOnPokemon]
    missing=table_names.reject{|key|ItemHandlers.const_defined?(key,false)}
    return refuse!(kind,"native handler tables missing #{missing.inspect}") unless missing.empty?
    tables=table_names.to_h{|key|[key,ItemHandlers.const_get(key,false)]}
    return refuse!(kind,"native explicit handler storage not recognized") unless tables.values.all?{|table|table.is_a?(ItemHandlerHash) &&
      table.instance_variable_get(:@hash).is_a?(Hash) && table.instance_variable_get(:@add_ifs).is_a?(Hash)}
    collision=ids.find{|i|tables.values.any?{|t|t.instance_variable_get(:@hash).key?(ITEM_MAP[i])}}
    return refuse!(kind,"explicit new handler collision #{collision.inspect}") if collision
    material=GameData::Item.try_get(:GIMMIGHOULCOIN)
    exp=GameData::Item.try_get(:EXPCANDYS)
    return refuse!(kind,"native GimmighoulCoin or XS/S candy donor unavailable/important") unless material && exp && !material.is_important? && !exp.is_important?
    plan=ids.map do |i|
      if kind==:inventory
        [inventory_attrs(i,material.pocket),nil]
      else
        source=ALIASES.fetch(i)[1]
        donor=GameData::Item.try_get(source)
        return refuse!(kind,"native donor absent #{source}") unless donor
        # Canonical items are legacy raw nonconsumables; campaign Economy.rb
        # intentionally makes paid consumables effective when BlueCampaign.active?.
        # Preserve that contextual canonical behavior, but create separately
        # requested Paldea aliases whose raw consumable flag works in any region.
        raw=donor.instance_variable_get(:@consumable)
        return refuse!(kind,"native donor #{source} raw consumable #{raw.inspect} not false") unless raw==false
        return refuse!(kind,"donor #{source} is machine; unsafe alias") if donor.is_machine?
        return refuse!(kind,"donor #{source} identity/field semantics mismatch") unless donor.id==source && donor.field_use==1 && donor.battle_use==0
        return refuse!(kind,"donor #{source} lacks compiled legacy KeyItem flag: #{Array(donor.flags).inspect}") unless Array(donor.flags).any?{|f|f.to_s.casecmp?("KeyItem")}
        effective=donor.consumed_after_use?
        if effective
          owner=donor.method(:consumed_after_use?).owner
          known=defined?(BlueCampaign::ConsumableItems) && owner==BlueCampaign::ConsumableItems &&
            BlueCampaign.active? && BlueCampaign.paid_consumable?(source)
          return refuse!(kind,"unexpected effective consumability of #{source}: owner #{owner}") unless known
        end
        # A new numeric alias must not rely on the contextual paid override.
        if defined?(BlueCampaign) && BlueCampaign.respond_to?(:paid_consumable?) &&
           BlueCampaign.paid_consumable?(ITEM_MAP[i])
          return refuse!(kind,"new #{ITEM_MAP[i]} unexpectedly uses contextual paid override")
        end
        h=handler(i,source)
        return refuse!(kind,"native canonical effect handler #{source} returned #{h.class}") unless h.is_a?(Proc)
        pocket=i==50 ? exp.pocket : donor.pocket
        return refuse!(kind,"native donor #{source} uses invalid pocket #{pocket.inspect}/#{PokemonBag.pocket_count}") unless pocket.is_a?(Integer) && pocket.between?(1,PokemonBag.pocket_count)
        [alias_attrs(i,donor,pocket),h]
      end
    end
    done=[]
    plan.each do |attrs,h|
      id=attrs.fetch(:id);done<<[id,h]
      GameData::Item.register(attrs)
      row=GameData::Item.get(id)
      raise "invalid raid item #{id}: #{[row.id,row.is_key_item?,row.is_important?,row.field_use,row.battle_use,row.pocket,row.consumed_after_use?].inspect}" unless row.id==id && !row.is_key_item? &&
        !row.is_important? && row.field_use==attrs[:field_use] && row.battle_use==0 &&
        row.pocket==attrs[:pocket] && row.consumed_after_use? &&
        row.instance_variable_get(:@consumable)==true &&
        Array(row.flags).none?{|f|f.to_s.casecmp?("KeyItem")}
      effective=tables.select{|key,table|table[id]}
      raise "extra reward effective handler collision #{id}: #{effective.keys.inspect}" unless effective.empty?
      ItemHandlers::UseOnPokemon.add(id,h) if h
      raise "extra reward native handler mismatch #{id}" if h && !ItemHandlers::UseOnPokemon[id].equal?(h)
      raise "alias batch use refused #{id}" if ItemHandlers::UseOnPokemonMaximum[id]
    end
    GameData::Item.singleton_class.prepend(IconSelection) unless GameData::Item.singleton_class.ancestors.include?(IconSelection)
    @bound_db=db
    @bound_ids=Array(@bound_ids)+ids
    true
  rescue StandardError,ScriptError=>err
    (done||[]).reverse_each do |id,h|
      db.delete(id)
      ItemHandlers::UseOnPokemon.remove(id) if h
    end
    refuse!(kind,"register #{(done||[]).last && (done||[]).last[0]}: #{err.class}: #{err.message}")
  end

  def self.bind_inventory!;bind_group!(:inventory);end
  def self.bind_consumables!;bind_group!(:aliases);end
  def self.bind!; a=bind_inventory!;b=bind_consumables!;a && b;end
end
