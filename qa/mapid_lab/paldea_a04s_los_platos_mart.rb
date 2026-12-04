# A04s detached Los Platos only. No global store, inventory, LP source, game or save hooks.
require "json"
require "digest"

module PaldeaLosPlatosMart
  OWNER="paldea:sv:los_platos:pokemart".freeze
  MAP=8001
  FRONT=[29,11,8].freeze
  CURRENCIES=%w[money LP].map(&:freeze).freeze
  BADGES=%w[CORTONDO ARTAZON LEVINCIA CASCARRAFA MEDALI MONTENEVERA ALFORNADA GLASEADO].map(&:freeze).freeze
  CATALOG_SHA256="62859f55edd72cbb918421a76ac15659138537cfaf5b0c470a946cd6981e937d".freeze
  COUNTS=[9,12,13,15,17,19,20,23,25].freeze
  # Independent inputs: later code must bind finite balances and actual bag capacity from the engine.
  Context=Struct.new(:owner,:map,:pose,:regional_badges,:was_action,keyword_init:true)
  Ledger=Struct.new(:version,:wallet,:inventory,:room,:native_items,keyword_init:true)
  Proposal=Struct.new(:catalog_entry,:version,:coin,:count,:amount,:snapshot,keyword_init:true)
  Change=Struct.new(:expected_version,:wallet,:inventory,:payment,:received,keyword_init:true)

  def self.valid_context?(c)
    c.instance_of?(Context) && c.owner==OWNER && c.map==MAP && c.pose==FRONT &&
      c.was_action.equal?(true) && c.regional_badges.is_a?(Array) &&
      c.regional_badges.uniq==c.regional_badges && (c.regional_badges-BADGES).empty?
  end

  def self.read_source(path)
    data=File.binread(path)
    raise ArgumentError,"Los Platos source roster hash differs" unless Digest::SHA256.hexdigest(data)==CATALOG_SHA256
    spec=JSON.parse(data)
    rows=spec.fetch("stock")
    raise ArgumentError,"source catalog changed shape" unless spec["map"]==MAP &&
      spec["owner"]==OWNER && spec["front"]==FRONT && spec["currencies"]==CURRENCIES &&
      spec["paldea_badges"]==BADGES && rows.length==25 && rows.map { |e| e["id"] }.uniq.length==25 &&
      (0..8).map { |n| rows.count { |e| e["min_badges"]<=n } }==COUNTS
    rows.each do |r|
      r.each_value { |v| v.freeze }
      r.freeze
    end
    rows.freeze
  end

  def self.visible(catalog,context)
    return [] unless valid_context?(context)
    catalog.select { |r| r["min_badges"]<=context.regional_badges.length }
  end

  def self.valid_native_binding?(binding,item)
    binding.is_a?(Hash) && binding["id"]==item &&
      binding["sellable"].equal?(true) && binding["key_item"].equal?(false) &&
      binding["consumable"].equal?(true)
  end

  def self.counter_snapshot(context,ledger,coin,row)
    return nil unless ledger.instance_of?(Ledger) && ledger.version.is_a?(Integer) &&
      ledger.version>=0 && ledger.wallet.is_a?(Hash) && ledger.inventory.is_a?(Hash) &&
      ledger.room.is_a?(Hash) && ledger.native_items.is_a?(Hash)
    key=row["id"]
    balance=ledger.wallet[coin]
    previous=ledger.inventory.fetch(key,0)
    room=ledger.room[key]
    return nil unless [balance,previous,room].all? { |n| n.is_a?(Integer) && n>=0 } &&
                      valid_native_binding?(ledger.native_items[key],key)
    [context.regional_badges.map { |b| b.dup.freeze }.sort.freeze,balance,previous,room].freeze
  end

  def self.quote(catalog,context,ledger,id,quantity,coin)
    return nil unless CURRENCIES.include?(coin) && quantity.is_a?(Integer) && quantity>0
    row=visible(catalog,context).find { |e| e["id"]==id }
    return nil unless row
    check=counter_snapshot(context,ledger,coin,row)
    return nil unless check && check[3]>=quantity
    cost=row["cost"]*quantity
    return nil unless check[1]>=cost
    Proposal.new(catalog_entry:row,version:ledger.version,coin:CURRENCIES.fetch(CURRENCIES.index(coin)),
                 count:quantity,amount:cost,snapshot:check).freeze
  end

  def self.confirm(catalog,context,current,quote,accepted)
    return nil unless accepted.equal?(true) && quote.instance_of?(Proposal)
    item=quote.catalog_entry["id"]
    updated=self.quote(catalog,context,current,item,quote.count,quote.coin)
    return nil unless updated && updated==quote
    # Copy rather than touch bag/wallet. Only a future verified event can commit the pair at this version.
    wallet=current.wallet.merge(quote.coin=>quote.snapshot[1]-quote.amount).freeze
    bag=current.inventory.merge(item=>quote.snapshot[2]+quote.count).freeze
    Change.new(expected_version:current.version,wallet:wallet,inventory:bag,
               payment:[quote.coin,quote.amount].freeze,received:[item,quote.count].freeze).freeze
  end
end
