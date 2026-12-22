# frozen_string_literal: true
# Poco Path QA. Only the dry exterior corridor after the native prologue.
module PaldeaFreeWalkPocoPath8028QA
  SPEC={
    8028=>[52,67,633,"a27fb471bd53fb6ff456e805ca0eac5362b4bf9e8d46e93d372379db3b289a52",[
      [14,12,19],[14,25,27],[15,12,19],[15,26,27],[16,11,20],[16,27,27],[17,11,21],[17,27,27],[18,10,22],[19,9,22],
      [20,10,23],[21,10,24],[22,10,25],[23,9,25],[24,9,25],[25,6,6],[25,8,25],[26,5,25],[27,1,2],[27,5,7],
      [27,9,25],[27,30,30],[28,1,7],[28,9,25],[28,30,30],[29,1,1],[29,4,25],[29,30,30],[30,1,1],[30,4,6],
      [30,8,25],[30,30,30],[31,1,25],[31,30,30],[32,1,24],[32,30,30],[33,1,5],[33,7,24],[33,30,30],[34,1,23],
      [34,29,30],[35,1,4],[35,6,23],[35,29,30],[36,1,3],[36,5,22],[36,28,30],[37,1,2],[37,4,22],[37,28,30],
      [38,1,1],[38,3,21],[38,27,30],[39,2,21],[39,27,30],[40,1,20],[40,26,30],[41,26,30],[42,25,30],[43,26,30],
      [44,26,30],[45,26,30],[46,27,30],[47,22,22],[47,27,30],[48,22,22],[48,27,30],[49,27,30],[50,26,30],[51,26,30],
      [52,26,30],[53,26,30],[54,25,30],[55,25,30],[56,25,30],[57,24,30],[58,24,30],[59,24,30],
    ].freeze,nil].freeze,
  }.freeze
  @verified={}
  def self.clone?
    BlueKalosAndroidBoot.owned? && Paldea02::PREFIX=="Paldea02-20261219-8f61-"
  end
  @opened={}
  def self.finished?(id)
    id==8028 && $PokemonGlobal && defined?(PaldeaOpeningLighthouse) && defined?(PaldeaTreasureHunt) &&
      PaldeaOpeningLighthouse.viewed?($PokemonGlobal) && PaldeaTreasureHunt.briefed?($PokemonGlobal)
  rescue StandardError,ScriptError
    false
  end
  def self.restore_unconfirmed_map(id,raw)
    row=@opened[id]
    return unless row && row[0].equal?(raw)
    row[1].each do |x,y|
      next unless raw.data[x,y,0]==385 && raw.data[x,y,1]==0 && raw.data[x,y,2]==0
      raw.data[x,y,0]=384
    end
    @opened.delete(id)
  end
  def self.apply(id,raw,role)
    spec=SPEC[id]
    return false unless spec && @verified[id] && clone? && raw.is_a?(RPG::Map) &&
      [raw.width,raw.height]==spec[0,2] && raw.events.is_a?(Hash) &&
      (role.passages[384]&15)==15 && (role.passages[385]&15)==0 && role.terrain_tags[385]==0
    unless finished?(id)
      restore_unconfirmed_map(id,raw)
      return false
    end
    existing=@opened[id]
    @opened[id]=[raw,[]] unless existing && existing[0].equal?(raw)
    occupied={}
    raw.events.each_value{|event|occupied[[event.x,event.y]]=true}
    count=0
    spec[4].each do |y,first,last|
      (first..last).each do |x|
        next if occupied[[x,y]] || raw.data[x,y,0]!=384 || raw.data[x,y,1]!=0 || raw.data[x,y,2]!=0
        raw.data[x,y,0]=385
        @opened[id][1]<<[x,y]
        count+=1
      end
    end
    Paldea02.note("PALDEA_POCO_PATH_8028_FREE_WALK map=#{id} land=#{count} expected=#{spec[2]}") if count>0
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("PALDEA_POCO_PATH_8028_FREE_WALK_SKIPPED",e)
    false
  end
  module LoadCached
    def load_map(*a,**kw,&blk)
      result=super
      begin
        if $map_factory.is_a?(PokemonMapFactory)
          $map_factory.maps.each do |live|
            next unless live.is_a?(Game_Map) && PaldeaFreeWalkPocoPath8028QA::SPEC.key?(live.map_id)
            PaldeaFreeWalkPocoPath8028QA.apply(live.map_id,live.instance_variable_get(:@map),live)
          end
        end
      rescue StandardError,ScriptError=>e
        Paldea02.fail_at("PALDEA_POCO_PATH_8028_FREE_WALK_LOAD_SKIPPED",e)
      end
      result
    end
  end
  def self.bind!
    return false unless clone?
    return true if @bound
    crypto=BlueMapIDKalosStartSeal.crypto
    PaldeaAndroidDisposableProfile.verify!("Data/blue-paldea-opening/Story.rb","3ef58d2e35052f84f60412bf0049b9903c16038fcf53ef588b1ca23780e1ce95",crypto,500_000)
    PaldeaAndroidDisposableProfile.verify!("Data/blue-paldea-integrated-qa/Event8028-14.rxdata","bdc78fe93de0619e5d5586a5c281731025aeaeb99922990020985dc1b009e529",crypto,32_000)
    PaldeaAndroidDisposableProfile.verify!("Data/blue-paldea-integrated-qa/Event8028-15.rxdata","cf5bc290295ed66f1f619e821e1ba4501fa616df620ebf1493e43c791150e7b1",crypto,32_000)
    SPEC.each do |id,spec|
      begin
        path="Data/blue-paldea-opening/Map#{id}.rxdata"
        begin
          PaldeaAndroidDisposableProfile.verify!(path,spec[3],crypto,2_000_000)
        rescue StandardError,ScriptError
          raise unless spec[5]
          PaldeaAndroidDisposableProfile.verify!(path,spec[5],crypto,2_000_000)
        end
        @verified[id]=true
      rescue StandardError,ScriptError=>e
        Paldea02.fail_at("PALDEA_POCO_PATH_8028_FREE_WALK_BASE_SKIPPED_#{id}",e)
      end
    end
    return false if @verified.empty?
    EventHandlers.add(:on_game_map_setup,:paldea_qa_poco_path_8028_free_walk,
      proc{|id,map,tileset| PaldeaFreeWalkPocoPath8028QA.apply(id,map,tileset)})
    Game.singleton_class.prepend(LoadCached) unless Game.singleton_class.ancestors.include?(LoadCached)
    @bound=true
  end
end
PaldeaFreeWalkPocoPath8028QA.bind!
