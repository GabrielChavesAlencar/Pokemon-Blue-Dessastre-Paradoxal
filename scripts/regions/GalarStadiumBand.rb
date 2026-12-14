# Namespaced Galar band recognition, not a global Dynamax flag.
# The signed native stadium witness must explicitly bind each Battle instance.
module BlueGalarStadiumBand
  BAND=:BLUE_GALAR_DYNAMAXBAND
  STATE=:@blue_galar_stadium_band_context
  ROLES=%i[milo nessa kabu bea allister opal gordie melony raihan wyndon_cup].freeze

  def self.bind!(battle,scope:,attest:,active:)
    return false unless defined?(Battle) && battle.is_a?(Battle) &&
      !battle.instance_variable_defined?(STATE) &&
      scope.is_a?(Hash)&&scope.keys.sort==[:map_id,:revision,:role]&&ROLES.include?(scope[:role])&&
      scope[:map_id].is_a?(Integer)&&scope[:map_id].between?(7000,7999)&&
      scope[:revision].is_a?(String)&&scope[:revision].match?(/\A[a-f0-9]{64}\z/)&&
      [attest,active].all?{|v|v.is_a?(Proc)}&&
      Battle.method_defined?(:pbHasDynamaxBand?)&&Battle.method_defined?(:pbGetDynamaxBandName)
    map=$game_map; meta=$PokemonGlobal; player=$player
    return false unless in_galar? && map && map.map_id==scope[:map_id] && meta && player
    receipt=band_receipt(meta,player)
    return false unless receipt
    token=scope.merge(revision:scope[:revision].dup.freeze).freeze
    context={token:token,map:map,meta:meta,player:player,receipt:receipt,attest:attest,active:active}.freeze
    return false unless attest.call(:bind,battle,token,map,player,meta)==true
    battle.singleton_class.prepend(ScopedBand)
    battle.instance_variable_set(STATE,context)
    true
  rescue StandardError
    false
  end

  def self.close!(battle)
    return false unless battle && battle.instance_variable_get(STATE).is_a?(Hash)
    battle.instance_variable_set(STATE,:closed)
    true
  end

  # :stock means defer to the original DBK method; nil means the signed
  # Galar player slot has no eligible band. No other eligibility is changed.
  def self.eligible_item(battle,idx)
    context=battle.instance_variable_get(STATE)
    return :stock unless context.is_a?(Hash)
    return :stock unless idx.is_a?(Integer)&&idx>=0&&battle.battlers[idx]&&battle.pbOwnedByPlayer?(idx)
    return nil unless in_galar? && $game_map.equal?(context[:map]) &&
      $PokemonGlobal.equal?(context[:meta]) && $player.equal?(context[:player]) &&
      context[:active].call(battle)==true &&
      context[:attest].call(:check,battle,context[:token],$game_map,$player,$PokemonGlobal)==true &&
      band_receipt($PokemonGlobal,$player)==context[:receipt] && $bag && $bag.has?(BAND)
    item=GameData::Item.try_get(BAND)
    item if item && item.id==BAND && item.pocket==8 && item.has_flag?("KeyItem") &&
      !item.has_flag?("DynamaxBand") && item.field_use==0 && item.move.nil?
  rescue StandardError
    nil
  end

  def self.in_galar?
    defined?(BlueRegions)&&BlueRegions.snapshot&.fetch("current",nil)=="GALAR"
  end

  def self.band_receipt(meta,player)
    contract=defined?(BlueGalarRoute2Story)&&BlueGalarRoute2Story.active
    row=contract&.band_receipt(meta)
    row if row.is_a?(Hash)&&row.keys.sort==[:item,:owner_id,:schema,:source,:starter_personal_id]&&
      row[:schema]==1&&row[:owner_id]==player.id&&row[:starter_personal_id].is_a?(Integer)&&
      row[:item]==BAND&&row[:source]==:magnolia_exchange
  end

  module ScopedBand
    def pbHasDynamaxBand?(idxBattler)
      item=BlueGalarStadiumBand.eligible_item(self,idxBattler)
      item==:stock ? super : !item.nil?
    end
    def pbGetDynamaxBandName(idxBattler)
      item=BlueGalarStadiumBand.eligible_item(self,idxBattler)
      return super if item==:stock || !item
      item.name
    end
  end
  private_class_method :in_galar?,:band_receipt
end
