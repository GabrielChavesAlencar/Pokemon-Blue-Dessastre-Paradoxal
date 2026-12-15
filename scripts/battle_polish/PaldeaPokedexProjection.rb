# frozen_string_literal: true
# Scene-only adapter. No install, runtime mutation, Fly lease or save writes.
require "json"
require "digest"

module BluePaldeaPokedexProjection
  View = Struct.new(:map, :version, :types, :step_chances)
  class SelectedMethods < Hash; end
  class AnchorMetadata
    def initialize(native);@native=native;freeze;end
    def id;@native.id;end
    def name;@native.name;end
    def has_flag?(flag);@native.has_flag?(flag);end
    def town_map_position;@native.town_map_position.dup.freeze;end
    def town_map_size;nil;end  # Certified anchor only; no unsigned neighbor cells.
  end
  STEP = %i[Land LandMorning LandDay LandEvening LandNight Cave CaveMorning CaveDay
            CaveEvening CaveNight Water WaterMorning WaterDay WaterEvening WaterNight].freeze

  # An independently verified native atlas projection receipt, not the
  # encounter table and never a source of map ownership or transport.
  # There is no production seal committed in this branch.
  def self.bind_points!(raw, expected_sha256:)
    raise ArgumentError,"atlas point seal already set" if @points
    raise ArgumentError,"atlas point receipt SHA mismatch" unless raw.is_a?(String) &&
      raw.bytesize<=262_144 && expected_sha256.is_a?(String) &&
      expected_sha256.match?(/\A[0-9a-f]{64}\z/) && Digest::SHA256.hexdigest(raw)==expected_sha256
    plan=JSON.parse(raw)
    raise ArgumentError,"malformed atlas point receipt" unless plan.is_a?(Hash) &&
      plan.keys.sort==%w[format points] && plan["format"]==1 && plan["points"].is_a?(Array) &&
      !plan["points"].empty?
    points={}
    plan["points"].each do |row|
      raise ArgumentError,"malformed signed atlas point" unless row.is_a?(Array) && row.length==2
      mid,point=row
      raise ArgumentError,"duplicate or malformed signed atlas point" unless mid.is_a?(Integer) && mid>0 &&
        !points.key?(mid) && point.is_a?(Array) && point.length==3 &&
        point.all? { |n| n.is_a?(Integer) && n>=0 }
      points[mid]=point.freeze
    end
    @points=points.freeze
    @seal=expected_sha256.dup.freeze
  end

  def self.active?(atlas)
    atlas && atlas.owner=="PALDEA" && defined?(BluePaldeaHabitat) &&
      BluePaldeaHabitat.respond_to?(:dex_maps) && !BluePaldeaHabitat.dex_maps.empty?
  end

  def self.marker_metadata(mid,native,atlas)
    return native unless native && @points && @points[mid]==native.town_map_position &&
      atlas.index==@points[mid][0] && BluePaldeaHabitat.dex_maps.include?(mid)
    AnchorMetadata.new(native)
  end

  def self.point?(atlas,mid)
    expected=@points && @points[mid]
    return false unless expected
    metadata=GameData::MapMetadata.try_get(mid)
    return false unless metadata && (!metadata.respond_to?(:has_flag?) ||
      !metadata.has_flag?("HideEncountersInPokedex"))
    # Inherited atlas points are useful for navigation, not authorization to
    # paint a signed managed habitat: this map must itself own this exact point.
    expected==metadata.town_map_position && expected==BlueMapIDRegionalAtlas.point_for(atlas,mid) &&
      atlas.index==expected[0]
  end

  def self.query(scene)
    raw=scene.instance_variable_get(:@species)
    return nil unless raw
    data=GameData::Species.try_get(raw)
    return nil unless data
    form=data.form
    native_form=scene.instance_variable_get(:@form)
    form=native_form if form==0 && native_form.is_a?(Integer) && native_form>=0
    [raw,data.species,form].freeze
  end

  def self.stamp(scene)
    [@seal,BluePaldeaHabitat.dex_variant,query(scene),$PokemonGlobal&.encounter_version]
  end

  def self.merge_types(old, overlay)
    old.to_h.reject { |name,_| STEP.include?(name) }.merge(overlay)
  end

  def self.selected_types(types, sel)
    result=SelectedMethods.new
    return result.freeze unless sel
    raw, species, form=sel
    types.each do |method,slots|
      rows=slots.to_a.filter_map do |slot|
        data=GameData::Species.try_get(slot[1])
        # ARM tests against both base species and the raw Dex slot id. Only
        # after exact form match do we present that already-selected slot id;
        # this ephemeral copy never goes into the native registry.
        [slot[0],raw,slot[2],slot[3]].freeze if data && data.species==species && data.form==form
      end
      result[method]=rows.freeze unless rows.empty?
    end
    result.freeze
  end

  def self.rows(atlas,scene,version,native)
    managed=BluePaldeaHabitat.dex_maps
    variant=BluePaldeaHabitat.dex_variant
    sel=query(scene)
    seen={}
    visible=native.filter_map do |row|
      next row unless managed.include?(row.map)
      next unless point?(atlas,row.map)
      seen[row.map]=true
      projected=selected_types(merge_types(row.types,BluePaldeaHabitat.dex_methods(row.map,variant)),sel)
      View.new(row.map,version,projected,{}.freeze).freeze unless projected.empty?
    end
    managed.each do |mid|
      next if seen[mid] || !point?(atlas,mid)
      projected=selected_types(BluePaldeaHabitat.dex_methods(mid,variant),sel)
      visible << View.new(mid,version,projected,{}.freeze).freeze unless projected.empty?
    end
    visible
  end
end
