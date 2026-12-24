# frozen_string_literal: true
# Clone QA: Atlas final/vermelho; altera somente a primeira camada do mapa 8039.
module PaldeaAtlasRedMaskP36Map8039CentroFinoQA
  MAP=8039
  SIZE=[68,44].freeze
  OPEN=[[20,41,41],[21,43,43],[27,34,34],[40,21,21],[40,23,23],[40,30,30],[41,23,23],[41,31,31]].freeze
  BLOCK=[[20,30,31],[20,42,42],[21,23,23],[23,28,28],[25,31,31],[30,30,30],[31,13,13],[31,20,22],[32,7,7],[32,12,12],[41,35,35]].freeze
  EVENTS={}.freeze
  PINS={"Data/blue-paldea-campaign-android/Map8039.rxdata"=>"849b43717442164f1d91509dbb837301c2f4eb7a41b16d4702b909e16a88278b","Data/blue-paldea-integrated-qa/PaldeaFreeWalkDalizapa8039QA.rb"=>"cdf80562a43798ed19bacc98e9fee20a37596082b585ce6dea2e1564040d23b5","Data/blue-paldea-integrated-qa/Mapas.rb"=>"17bdbc875051d0fc9e3d6b07234e23d99752367c3ebbf4c2f9969ea875bce0f8","Data/blue-paldea-campaign-android/Role8039.rxdata"=>"057aca5b22d652eabe9f7ef0d94852bb931e8dd17e5befcaab0c48e28560177b","Graphics/Pictures/PaldeaApproved8039/000.png"=>"906e8b497a8cdd70a9f4bb945caee6d70e7dc34fd9e9f225f1c1cfbb3e340969","Graphics/Pictures/PaldeaApproved8039/001.png"=>"b82149a51fe1d291bfa5ab3c05e9e9f6978dca6ad93e66fa833cb274dd65ed6f","Graphics/Pictures/PaldeaApproved8039/002.png"=>"196fe74e293646dd59dea88f7da399b1d2fb6a470535e25731d07f155a411bb2","Graphics/Pictures/PaldeaApproved8039/003.png"=>"90bdb630cf6ae7bd62a3111dd30c05b5f08e201ce3d7a25bb21be71b6e899338","Graphics/Pictures/PaldeaApproved8039/004.png"=>"873890429757c48c226731d8268a9acf52deac5d6c2614eb90d7538777f6363a","Graphics/Pictures/PaldeaApproved8039/005.png"=>"3c0dbf10d6b680d1d037c960726e7bbf411c6c97d0363022f27f85c7bc2679f2","Graphics/Pictures/PaldeaApproved8039/006.png"=>"59058ed1f0a93df7adac05e0f547d14f1f704ffa6a4324fed74f93180bad7cf5","Graphics/Pictures/PaldeaApproved8039/007.png"=>"42bf67c4f539544ca05eedb3be9554b31549a5e7090063da2dd6520b06b7872f","Graphics/Pictures/PaldeaApproved8039/008.png"=>"2e9e366f51b703ce0d7365ac19ab8d2a579932321f2418c92b27ea5114125e09","Graphics/Pictures/PaldeaApproved8039/009.png"=>"e8511bab6d97c56e3235f7f917220a27f3ae0a7a723d55858a8dc618f00c3773","Graphics/Pictures/PaldeaApproved8039/010.png"=>"60c0994310535fa62dac38d40ddaa8589a048d126b5bc56ddf28a75cb90898ed","Graphics/Pictures/PaldeaApproved8039/011.png"=>"e009b3c3b4bfc1974764e613bee2bd0ff3cce94a2596299667f2d07c3d8d48e4","Graphics/Pictures/PaldeaApproved8039/012.png"=>"b44925c42a17949b5131bbfe26e1afdd84803d82c12dae83bd1005121f18bbb5","Graphics/Pictures/PaldeaApproved8039/013.png"=>"02f76648c984358566dbbee2c3de977aa1c141eb22ac5416d814fcf6a58efaaa","Graphics/Pictures/PaldeaApproved8039/014.png"=>"e00e16c5467395cbe0b873ee0a9636e2ed0057041e4d27afc9cfcac08e444b9c"}.freeze
  def self.owned?
    defined?(BlueKalosAndroidBoot) && BlueKalosAndroidBoot.owned? &&
      defined?(Paldea02::PREFIX) && Paldea02::PREFIX=="Paldea02-20261219-8f61-"
  end
  def self.apply!(id, raw, role, live=nil)
    return false unless @enabled && id==MAP && owned? &&
      defined?(PaldeaIntegrated) && PaldeaIntegrated.approved?(MAP) &&
      PaldeaIntegrated.zoom(MAP)==1 && raw.is_a?(RPG::Map) &&
      [raw.width,raw.height]==SIZE
    return false unless role && (role.passages[384]&15)==15 &&
      (role.passages[385]&15)==0 && role.priorities[384]==0 &&
      role.priorities[385]==0 && role.terrain_tags[384]==0 && role.terrain_tags[385]==0
    return false unless EVENTS.all?{|i,v| e=raw.events[i]; e && [e.x,e.y]==v}
    occupied={}
    raw.events.each_value{|e| occupied[[e.x,e.y]]=true}
    live.events.each_value{|e| occupied[[e.x,e.y]]=true} if live
    data=raw.data
    changes=[]
    [[OPEN,385],[BLOCK,384]].each do |rows,value|
      rows.each do |y,a,b|
        (a..b).each do |x|
          next if occupied[[x,y]]
          before=data[x,y,0]
          return false unless (before==384 || before==385) && data[x,y,1]==0 && data[x,y,2]==0
          changes << [x,y,before,value] unless before==value
        end
      end
    end
    changed=[]
    begin
      changes.each do |x,y,before,v|
        data[x,y,0]=v
        changed << [x,y,before]
      end
    rescue StandardError,ScriptError
      changed.reverse_each{|x,y,before| data[x,y,0]=before}
      raise
    end
    Paldea02.note("PALDEA_ATLAS_RED_MASK_P36 map=#{MAP} changes=#{changed.length}") unless changed.empty?
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("PALDEA_ATLAS_RED_MASK_P36_ERROR",e)
    false
  end
  module CachedMap
    def load_map(*args,**kwargs,&block)
      result=super
      if PaldeaAtlasRedMaskP36Map8039CentroFinoQA.owned? && $map_factory.is_a?(PokemonMapFactory)
        $map_factory.maps.each do |live|
          next unless live.is_a?(Game_Map) && live.map_id==PaldeaAtlasRedMaskP36Map8039CentroFinoQA::MAP
          PaldeaAtlasRedMaskP36Map8039CentroFinoQA.apply!(live.map_id,live.instance_variable_get(:@map),live,live)
        end
      end
      result
    end
  end
  def self.bind!
    return false unless owned?
    crypto=BlueMapIDKalosStartSeal.crypto
    PINS.each{|path,digest| PaldeaAndroidDisposableProfile.verify!(path,digest,crypto,4_000_000)}
    @enabled=true
    EventHandlers.add(:on_game_map_setup,:paldea_atlas_red_mask_p36_8039_centrofinoqa,
      proc{|id,raw,role| PaldeaAtlasRedMaskP36Map8039CentroFinoQA.apply!(id,raw,role)})
    Game.singleton_class.prepend(CachedMap) unless Game.singleton_class.ancestors.include?(CachedMap)
    Paldea02.note("PALDEA_ATLAS_RED_MASK_P36_READY")
    true
  rescue StandardError,ScriptError=>e
    @enabled=false
    Paldea02.fail_at("PALDEA_ATLAS_RED_MASK_P36_DISABLED",e)
    false
  end
end
PaldeaAtlasRedMaskP36Map8039CentroFinoQA.bind!
