# Inactive explicit binding adapter. Requires MapIDGalarCompleteEncounterData.rb.
# Does not prepend global classes, create events, touch saves, or register map-wide
# encounters when loaded. The caller installs approved masks and chooses methods.
module MapIDGalarCompleteEncounters
  TABLES = MapIDGalarCompleteEncounterData::TABLES
  def self.valid_species?(key)
    return false unless key.is_a?(String) && key =~ /\A[A-Z0-9_]+\z/
    return true unless defined?(GameData::Species)
    GameData::Species.exists?(key.to_sym)
  end

  def self.reference_rows(table_id)
    row=TABLES[table_id]
    return nil unless row && row["rows"].sum { |s| s[0] }==100
    return nil unless row["rows"].all? { |s| s[0].is_a?(Integer) && s[0]>0 && valid_species?(s[1]) }
    row["rows"].map { |s| [s[0],s[1].to_sym,s[2],s[3]] }
  end

  # bindings: [{"table_id"=>"...", "source_area_id"=>..., "map_id"=>...,
  # "width"=>W,"height"=>H,"cells"=>[[x,y],...],
  # "map_sha256"=>"64 hex","mask_sha256"=>"64 hex","approved"=>true}]
  # SHA verification must be performed by the parent against real map body/mask.
  # No implicit mask, overlap, regional remapping, or weather fallback.
  def self.bind!(bindings)
    raise ArgumentError,"binding list" unless bindings.is_a?(Array)
    staged={}; coverage={}
    bindings.each do |b|
      id=b.fetch("table_id"); t=TABLES[id]
      raise ArgumentError,"unverified table #{id}" unless t && reference_rows(id)
      area=b.fetch("source_area_id"); map=b.fetch("map_id")
      raise ArgumentError,"unverified source area" unless t["area_ids"].include?(area)
      original_map_ok=t["map_ids"].include?(map)
      # Derived Route 9 map, only the approved split/proof may authorize.
      split_ok=t["map_ids"].include?(7019) && ((map==7147 && area==92 && b["source_y_offset"]==37) || (map==7148 && [92,94].include?(area) && b["source_y_offset"]==62)) &&
        b["source_map_id"]==7019 && b["split_manifest_sha256"].is_a?(String) && b["split_manifest_sha256"].match?(/\A[0-9a-fA-F]{64}\z/)
      raise ArgumentError,"wrong map" unless original_map_ok || split_ok
      raise ArgumentError,"missing approval" unless b["approved"]==true
      %w[map_sha256 mask_sha256].each do |k|
        raise ArgumentError,"missing digest #{k}" unless b[k].is_a?(String) && b[k].match?(/\A[0-9a-fA-F]{64}\z/)
      end
      required_gate=b["required_gate"]
      if t["method"]=="visible_water"
        required_gate="native_water_mode"
      elsif map==7012 && t["rows"].all?{|r|r[2]>=30}
        required_gate="water_bike"
      elsif map==7022 && t["rows"].all?{|r|r[2]>=40}
        required_gate="weald_reopened"
      end
      if required_gate
        raise ArgumentError,"invalid required gate" unless %w[water_bike weald_reopened native_water_mode].include?(required_gate)
      end
      actor_tag=b["actor_tag"]
      if actor_tag
        raise ArgumentError,"invalid actor channel" unless actor_tag.is_a?(String) && !actor_tag.empty? && %w[visible_land visible_ground visible_flying visible_water berry_tree].include?(t["method"]) && b["actor_proof_sha256"].is_a?(String) && b["actor_proof_sha256"].match?(/\A[0-9a-fA-F]{64}\z/)
      end
      w=b.fetch("width"); h=b.fetch("height"); cells=b.fetch("cells")
      raise ArgumentError,"invalid dimensions" unless w.is_a?(Integer) && h.is_a?(Integer) && w>0 && h>0
      raise ArgumentError,"empty mask" unless cells.is_a?(Array) && !cells.empty?
      cells.each do |q|
        raise ArgumentError,"invalid cell" unless q.is_a?(Array) && q.size==2 && q[0].is_a?(Integer) && q[1].is_a?(Integer) && q[0]>=0 && q[1]>=0 && q[0]<w && q[1]<h
        # Same cell + edition + method + condition can only have one table.
        t["conditions"].each do |weather|
          key=[map,q[0],q[1],t["edition"],t["method"],weather,actor_tag]
          raise ArgumentError,"ambiguous bound tile #{key}" if coverage[key] && coverage[key]!=id
          coverage[key]=id
        end
      end
      tag=[id,map,area]
      raise ArgumentError,"duplicate binding" if staged[tag]
      staged[tag]={"table"=>id,"area"=>area,"map"=>map,"width"=>w,"height"=>h,"actor_tag"=>actor_tag,"required_gate"=>required_gate,
                   "cells"=>cells.each_with_object({}) { |xy,out| out[xy.dup.freeze]=true }.freeze}.freeze
    end
    @coverage=coverage.freeze
    @bound=staged.freeze
    true
  end

  def self.unbind!; @bound={}.freeze; @coverage={}.freeze; end
  def self.bound_count; @bound ? @bound.size : 0; end

  # Indexed resolver for native hooks/actor controller; O(1) per tile.
  # lookup revalidates source area, exact dimensions, gates and region.
  def self.resolve_table(ctx,method,edition)
    return nil unless @coverage && ctx && ctx[:region].to_s=="GALAR" && ctx[:gate_ok]==true
    @coverage[[ctx[:map],ctx[:x],ctx[:y],edition.to_s,method.to_s,ctx[:weather].to_s,ctx[:actor_tag]]]
  end

  # Native caller passes actual region, saved edition policy, current weather and
  # specific method. gate_ok includes existing story, bike, capture-limit and
  # terrain/event checks. Fishing and berry tree caller passes condition "any".
  def self.lookup(table_id:, source_area_id:, map_id:, width:, height:, x:, y:,
                  region:, edition:, method:, condition:, gate_ok:, actor_tag:nil, gate_receipts:{})
    return nil unless region.to_s=="GALAR" && gate_ok==true && @bound
    b=@bound[[table_id,map_id,source_area_id]]
    return nil unless b && b["actor_tag"]==actor_tag && [width,height]==[b["width"],b["height"]] && b["cells"][[x,y]]
    return nil if b["required_gate"] && gate_receipts[b["required_gate"]]!=true && gate_receipts[b["required_gate"].to_sym]!=true
    t=TABLES[table_id]
    return nil unless t["edition"]==edition.to_s && t["method"]==method.to_s &&
                      t["conditions"].include?(condition.to_s)
    reference_rows(table_id)
  end

  # Returns [species_symbol, scaled_level]. Preserve the existing BlueCampaign
  # wild_level 45% rule. Do not reroll species or spawn before starter.
  # Original range remains in reference_rows for Dex and traceability.
  def self.pick(party:, rng:Random, scaler:nil, **ctx)
    return nil unless party.respond_to?(:empty?) && !party.empty?
    rows=lookup(**ctx)
    return nil unless rows
    return nil if !scaler && !defined?(BlueCampaign)
    level=(scaler ? scaler.call(party) : BlueCampaign.wild_level(party))
    return nil unless level.is_a?(Integer) && level.between?(1,100)
    roll=rng.rand(100)
    rows.each do |weight,identity,*_|
      return [identity,level] if roll<weight
      roll-=weight
    end
    nil
  end
end
