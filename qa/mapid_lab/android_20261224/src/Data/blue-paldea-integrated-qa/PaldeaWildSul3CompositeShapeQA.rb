# frozen_string_literal: true
# INACTIVE. Shape-only correction for the sealed Klawf composite. No movement,
# hook, role mutation, map mutation, coordinate expansion, pool/rate or save writes.
module PaldeaWildSul3CompositeShapeQA
  MID=8014
  OLD=[68,48].freeze
  SHAPE=[136,48].freeze
  SLOT=296
  IDS=[8000,8001,8002,8003,8004,8005,8006,8007,8008,8009,8010,8011,8012,8013,8014,8018,8019,8020,8021,8022,8023,8024,8025,8026,8028,8034,8038,8040,8092,8093,8101,8112].freeze
  # Base here is the removal candidate's permanent bytes; integrator must re-pin
  # any changed NaturalWide/Mine dependency after final merge, not remove checks.
  PINS={
    "Data/blue-paldea-opening/NativePort.rb"=>"c17b69ace870e1bc9d3179b5d7d4298750648588c103009db16d31878cdc2fdc",
    "Data/blue-paldea-opening/Map8014.rxdata"=>"8b8b05425be11f36cef1a190e3d78fc67c303f8ed9edbb6185863eb658dd41b6",
    "Data/blue-paldea-integrated-qa/KlawfAndroidPhysicalQA.rb"=>"05e461b9f23d86cd67b87beca344ad1e0939b46e7018801832c0f7c58a771ab3",
    "Data/blue-paldea-integrated-qa/KlawfChamberDonor8014.rxdata"=>"3f48829130956fa504abac082c1b8d3be0f8dd7749680a9001d5786a709c9e05",
    "Data/blue-paldea-integrated-qa/PaldeaOpenSouthernGroundR27QA.rb"=>"b331e01ac35b6f639b7096abc27d41018f6e361fff23b3e42b230f7de8f6f4b7",
    "Data/blue-paldea-integrated-qa/PaldeaWildNaturalRoutesPilotQA.rb"=>"ff9b03b6ffaff889c4731d12c9fb8bec4eec1ec0c861ccec17af16ab1494e05a",
    "Data/blue-paldea-integrated-qa/PaldeaWildNaturalWideQA.rb"=>"090a356f9c252ba7e55ab56c23625f543c05620241ce87457ea9d0842ca03bf9",
    "Data/blue-paldea-integrated-qa/PaldeaWildEastThreeMineQA.rb"=>"59b443ca24198dfcc2ace4dc7860827b3ab703a6b8ed670f29b96b85cae50d07"
  }.freeze
  def self.ready?;@bound==true;end
  def self.geometry?
    return false unless defined?(BluePocoPaldeaNative)&&BluePocoPaldeaNative.active?(MID)&&
      BluePocoPaldeaNative.dimensions(MID)==SHAPE&&BluePocoPaldeaNative::SLOT.fetch(MID)==SLOT&&
      defined?(PaldeaKlawfAndroidChamberQA::Override)&&
      BluePocoPaldeaNative.singleton_class.ancestors.include?(PaldeaKlawfAndroidChamberQA::Override)&&
      defined?(PaldeaOpenSouthernGroundQA)&&PaldeaOpenSouthernGroundQA.owned?&&
      PaldeaOpenSouthernGroundQA.instance_variable_get(:@enabled)==true
    # Existing sealed prepare_klawf! proof: original left outdoor and chamber donor.
    a=PaldeaOpenSouthernGroundQA.instance_variable_get(:@klawf)
    return false unless a.is_a?(Array)&&a.frozen?&&a.size==4
    base,den,owners,authorised=a
    base.is_a?(Table)&&den.is_a?(Table)&&
      [base.xsize,base.ysize,base.zsize]==[68,48,3]&&[den.xsize,den.ysize,den.zsize]==[136,48,3]&&
      owners.is_a?(Hash)&&owners.frozen?&&authorised.is_a?(Hash)&&authorised.frozen?&&
      [1,2,3,4,5,6,7].all?{|n|owners.key?(n)}&&
      authorised.key?(3*68+49)&&authorised.key?(3*68+50)&&
      authorised.keys.all?{|k|k.is_a?(Integer)&&k>=0&&k<68*48}
  rescue StandardError,ScriptError
    false
  end
  def self.stage(old)
    return nil unless old.is_a?(Hash)&&old.frozen?&&old.keys.sort==IDS
    zone=old[MID]
    return nil unless zone.is_a?(Array)&&zone.frozen?&&zone.size==3
    shape,cells,pool=zone
    row=PaldeaWildNaturalWideQA::DATA[MID]
    return nil unless shape==OLD&&row[:owner]=="native"&&row[:shape]==OLD&&
      row[:old].size==95&&row[:added].size==309&&
      cells.is_a?(Hash)&&cells.frozen?&&!cells.empty?&&pool.is_a?(Hash)&&pool.frozen?&&
      pool.size==8&&pool.values.none?(&:empty?)
    authorised=(row[:old]+row[:added]).to_h{|xy|[xy,true]}
    return nil unless authorised.size==404&&
      cells.keys.all?{|xy|xy.is_a?(Array)&&xy.size==2&&xy[0].is_a?(Integer)&&xy[1].is_a?(Integer)&&
        xy[0].between?(1,66)&&xy[1].between?(1,46)&&authorised.key?(xy)}&&
      cells.keys.all?{|xy|cells[xy].equal?(true)}&&
      cells.key?([49,3])&&cells.key?([50,3])
    # No recomputation, no pool replacement, same cell Hash and same pool object.
    replacement=[SHAPE,cells,pool].freeze
    merged=old.merge(MID=>replacement).freeze
    return nil unless merged[MID][1].equal?(cells)&&merged[MID][2].equal?(pool)&&
      (old.keys-[MID]).all?{|id|merged[id].equal?(old[id])}
    merged
  end
  def self.bind!(crypto,approved_copy:false)
    return true if ready?
    return false unless approved_copy.equal?(true)&&defined?(PaldeaWildNaturalRoutesPilotQA)&&
      PaldeaWildNaturalRoutesPilotQA.ready?&&PaldeaWildNaturalRoutesPilotQA.owned?&&
      defined?(PaldeaWildNaturalWideQA)&&PaldeaWildNaturalWideQA.instance_variable_get(:@bound)==true&&
      defined?(PaldeaWildEastThreeMineQA)&&PaldeaWildEastThreeMineQA.instance_variable_get(:@bound)==true&&
      geometry?
    PINS.each{|p,h|PaldeaAndroidDisposableProfile.verify!(p,h,crypto,32_000_000)}
    pilot=PaldeaWildNaturalRoutesPilotQA
    old=pilot.instance_variable_get(:@zones)
    merged=stage(old)
    return false unless merged&&pilot.instance_variable_get(:@zones).equal?(old)
    pilot.instance_variable_set(:@zones,merged)
    @bound=true
    Paldea02.note("PALDEA_WILD_SUL3_COMPOSITE_SHAPE_READY map=8014 shape=136x48 outdoor_only=1..66 cells=#{merged[MID][1].size}")
    true
  rescue StandardError,ScriptError=>e
    pilot.instance_variable_set(:@zones,old) if defined?(pilot)&&pilot&&defined?(merged)&&merged&&
      pilot.instance_variable_get(:@zones).equal?(merged)
    @bound=false
    Paldea02.fail_at("PALDEA_WILD_SUL3_COMPOSITE_SHAPE_REFUSED",e)
    false
  end
end
