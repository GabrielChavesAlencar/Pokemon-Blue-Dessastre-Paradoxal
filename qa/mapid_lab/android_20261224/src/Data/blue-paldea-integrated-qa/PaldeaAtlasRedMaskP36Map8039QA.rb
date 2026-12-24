# frozen_string_literal: true
# Clone QA: Atlas final/vermelho; altera somente a primeira camada do mapa 8039.
module PaldeaAtlasRedMaskP36Map8039QA
  MAP=8039
  SIZE=[68,44].freeze
  OPEN=[[14,32,32],[14,34,34],[15,32,32],[15,34,34],[16,26,26],[17,26,29],[18,26,28],[18,41,41],[18,48,48],[19,27,29],[19,40,41],[19,46,48],[20,20,24],[20,32,32],[20,35,35],[20,39,40],[20,44,48],[21,30,30],[21,36,36],[21,44,47],[22,34,38],[22,44,47],[23,36,40],[23,45,47],[24,32,32],[24,37,42],[24,47,47],[25,28,30],[25,38,42],[26,21,25],[26,29,30],[26,34,34],[26,40,46],[27,20,26],[27,29,31],[27,35,36],[27,39,41],[27,43,43],[27,45,46],[28,22,35],[28,38,39],[28,45,46],[29,22,28],[29,36,40],[30,21,29],[30,31,37],[31,14,14],[31,23,30],[31,34,37],[32,10,10],[32,13,18],[32,20,21],[32,23,33],[32,35,36],[33,1,5],[33,9,10],[33,13,13],[33,15,15],[33,17,17],[33,20,22],[33,24,29],[34,2,25],[34,30,32],[34,44,45],[34,62,62],[35,0,1],[35,3,4],[35,6,8],[35,10,11],[35,21,22],[35,26,33],[35,43,44],[35,55,62],[36,0,7],[36,16,19],[36,21,36],[36,42,44],[36,55,63],[37,19,23],[37,25,39],[37,42,42],[37,45,45],[37,58,64],[38,20,22],[38,25,27],[38,30,39],[38,42,42],[38,45,46],[38,58,62],[39,20,27],[39,30,38],[39,61,61],[40,20,20],[40,22,22],[40,24,29],[40,31,37],[41,21,22],[41,24,30],[41,32,33]].freeze
  BLOCK=[[0,0,67],[1,0,67],[2,0,67],[3,0,67],[4,0,67],[5,0,67],[6,0,67],[7,0,67],[8,0,67],[9,0,67],[10,0,67],[11,0,67],[12,0,67],[13,0,67],[14,0,31],[14,36,67],[15,0,31],[15,35,67],[16,0,25],[16,27,31],[16,35,67],[17,0,25],[17,30,30],[17,35,67],[18,0,25],[18,29,30],[18,35,40],[18,42,47],[18,49,67],[19,0,26],[19,30,31],[19,35,39],[19,42,45],[19,49,67],[20,0,19],[20,25,29],[20,36,38],[20,49,67],[21,0,22],[21,24,29],[21,35,35],[21,37,42],[21,48,67],[22,0,33],[22,39,43],[22,48,67],[23,0,27],[23,29,35],[23,41,44],[23,48,67],[24,0,31],[24,33,36],[24,43,46],[24,48,67],[25,0,27],[25,32,37],[25,44,67],[26,0,20],[26,26,28],[26,31,33],[26,35,39],[26,47,67],[27,0,19],[27,27,28],[27,32,33],[27,37,38],[27,42,42],[27,44,44],[27,47,67],[28,0,21],[28,36,37],[28,40,44],[28,47,67],[29,0,21],[29,29,35],[29,45,67],[30,0,20],[30,38,67],[31,0,12],[31,15,19],[31,38,67],[32,0,6],[32,8,9],[32,11,11],[32,19,19],[32,22,22],[32,34,34],[32,38,67],[33,0,0],[33,6,8],[33,11,12],[33,14,14],[33,16,16],[33,18,19],[33,23,23],[33,30,36],[33,42,67],[34,26,29],[34,33,43],[34,46,61],[34,63,67],[35,2,2],[35,5,5],[35,9,9],[35,12,20],[35,23,25],[35,34,42],[35,45,54],[35,63,67],[36,8,15],[36,20,20],[36,37,41],[36,45,54],[36,64,67],[37,1,18],[37,24,24],[37,40,41],[37,43,44],[37,46,57],[37,65,67],[38,0,19],[38,23,24],[38,28,29],[38,40,41],[38,43,44],[38,47,57],[38,63,67],[39,0,19],[39,28,29],[39,39,60],[39,62,67],[40,0,19],[40,38,67],[41,0,20],[41,34,34],[41,36,67],[42,0,67],[43,0,67]].freeze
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
      if PaldeaAtlasRedMaskP36Map8039QA.owned? && $map_factory.is_a?(PokemonMapFactory)
        $map_factory.maps.each do |live|
          next unless live.is_a?(Game_Map) && live.map_id==PaldeaAtlasRedMaskP36Map8039QA::MAP
          PaldeaAtlasRedMaskP36Map8039QA.apply!(live.map_id,live.instance_variable_get(:@map),live,live)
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
    EventHandlers.add(:on_game_map_setup,:paldea_atlas_red_mask_p36_8039_qa,
      proc{|id,raw,role| PaldeaAtlasRedMaskP36Map8039QA.apply!(id,raw,role)})
    Game.singleton_class.prepend(CachedMap) unless Game.singleton_class.ancestors.include?(CachedMap)
    Paldea02.note("PALDEA_ATLAS_RED_MASK_P36_READY")
    true
  rescue StandardError,ScriptError=>e
    @enabled=false
    Paldea02.fail_at("PALDEA_ATLAS_RED_MASK_P36_DISABLED",e)
    false
  end
end
PaldeaAtlasRedMaskP36Map8039QA.bind!
