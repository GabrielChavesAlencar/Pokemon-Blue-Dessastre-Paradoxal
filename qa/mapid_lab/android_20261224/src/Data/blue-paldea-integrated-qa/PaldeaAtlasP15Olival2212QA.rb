module AtlasPaldeaQAPreview
  SPECS={
    8000=>{file: "Data/blue-paldea-opening/Map8000.rxdata", sha: "c45b063670128ed084d041bc810d8ad46ce7ea296b18b88399557fa4973b8aff", size: [72, 36], add: [[63, 22], [63, 23], [63, 24]], near: [[64, 23]]},
    8010=>{file: "Data/blue-paldea-campaign-android/Map8010.rxdata", sha: "e108d9ca90050cbba4bacf3b1289db8c49cc25994c30cb0a00f5555ff5ac8cef", size: [113, 56], add: [[87, 17], [88, 17], [87, 18], [88, 18], [87, 19], [88, 19]], near: [[89, 17], [89, 18], [89, 19]]},
    8011=>{file: "Data/blue-paldea-campaign-android/Map8011.rxdata", sha: "d3a122b62c8cc9bfecdf35ea3f56183117d63f87647c103cc0df3a6612ce3f22", size: [96,53], add: [[69, 17], [69, 18], [69, 19], [70, 17], [70, 18], [70, 19], [71, 17], [71, 18], [71, 19], [86, 17], [86, 18], [86, 19], [87, 17], [87, 18], [87, 19]], near: [[72, 17], [72, 18], [72, 19], [85, 17], [85, 18], [85, 19]]},
    8012=>{file: "Data/blue-paldea-opening/Map8012.rxdata", sha: "364b49bb68a227edd382f64ec1904127822e56e3d5d0945d444da9435f5d6673", size: [81,52], add: [[38, 26], [38, 27], [38, 28]], near: [[39, 26], [39, 27], [39, 28]]},
    8013=>{file: "Data/blue-paldea-opening/Map8013.rxdata", sha: "38cd8c5f0c66a03da707162e747d1bb219ef61a88ee15a413ea3328b52d512d0", size: [69,52], add: [[28, 28], [29, 28], [30, 28], [31, 28], [32, 28], [33, 28]], near: [[34, 28]]},
  }.freeze
end
module AtlasPaldeaQAPreview
  CLOSED = [384, 0, 0].freeze
  OPEN   = [385, 0, 0].freeze
  SPECS.each_value do |s|
    [:add,:near].each { |k| s[k].each(&:freeze).freeze }
    s[:size].freeze
    s.freeze
  end

  def self.apply(map_id, raw, role, clone_ok:, checked_map_path:, checked_map_sha:)
    s = SPECS[map_id]
    return :blocked unless clone_ok == true && s &&
      checked_map_path == s[:file] && checked_map_sha == s[:sha] &&
      raw.is_a?(RPG::Map) && [raw.width, raw.height] == s[:size] &&
      raw.events.is_a?(Hash) && role &&
      role.passages[384] == 15 && role.passages[385] == 0 &&
      [384,385].all? { |i| role.terrain_tags[i] == 0 && role.priorities[i] == 0 }
    points = s[:add] + s[:near]
    return :blocked unless points.uniq == points && points.all? { |x,y|
      x > 1 && y > 1 && x < raw.width - 2 && y < raw.height - 2
    }
    return :blocked if raw.events.each_value.any? { |ev| points.any? { |x,y|
      (x - ev.x).abs + (y - ev.y).abs <= 1
    }}
    state = ->(p) { (0..2).map { |l| raw.data[p[0],p[1],l] } }
    return :blocked unless s[:near].all? { |p| state.call(p) == OPEN }
    before = s[:add].map { |p| state.call(p) }
    return :already_prepared if before.all? { |t| t == OPEN }
    return :blocked unless before.all? { |t| t == CLOSED }
    changed = []
    begin
      s[:add].each do |x,y|
        changed << [x,y]
        raw.data[x,y,0] = OPEN[0]
      end
      :prepared
    rescue StandardError, ScriptError
      changed.reverse_each do |x,y|
        raw.data[x,y,0] = CLOSED[0] if raw.data[x,y,0] == OPEN[0]
      end
      :blocked
    end
  end
end

module AtlasPaldeaQAPreview
  @verified={}
  def self.try_map(id,raw,role)
    spec=SPECS[id]
    return unless spec && @verified[id]==true
    return unless BlueKalosAndroidBoot.owned? && Paldea02::PREFIX=="Paldea02-20261219-8f61-"
    if id==8000
      return unless defined?(PaldeaFreeWalkPostPrologueQA) &&
        PaldeaFreeWalkPostPrologueQA.finished?(8000) &&
        PaldeaFreeWalkPostPrologueQA.instance_variable_get(:@verified).is_a?(Hash) &&
        PaldeaFreeWalkPostPrologueQA.instance_variable_get(:@verified)[8000]==true
    end
    if id==8012
      return unless defined?(PaldeaOpenPortoSul8012QA) &&
        PaldeaOpenPortoSul8012QA.instance_variable_get(:@enabled)==true
    end
    if id==8013
      return unless defined?(PaldeaOpenOliveMargin8013QA) &&
        PaldeaOpenOliveMargin8013QA.instance_variable_get(:@enabled)==true &&
        defined?(PaldeaOpenSouthernGroundQA) &&
        PaldeaOpenSouthernGroundQA.instance_variable_get(:@enabled)==true
    end
    result=apply(id,raw,role,clone_ok:true,checked_map_path:spec[:file],checked_map_sha:spec[:sha])
    Paldea02.note("ATLAS_P13_APPLY map=#{id} result=#{result} tiles=#{spec[:add].length}")
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("ATLAS_P13_MAP_SKIPPED",e)
  end
  def self.bind!
    return false unless defined?(BlueKalosAndroidBoot) && BlueKalosAndroidBoot.owned? &&
      defined?(Paldea02::PREFIX) && Paldea02::PREFIX=="Paldea02-20261219-8f61-"
    return false unless defined?(PaldeaRouteTrainerR18QA) &&
      PaldeaRouteTrainerR18QA.instance_variable_get(:@ready)==true
    return false unless defined?(PaldeaGroundItemsR16QA) &&
      PaldeaGroundItemsR16QA.instance_variable_get(:@approved).is_a?(Hash)
    return true if @bound
    SPECS.each do |id,spec|
      begin
        PaldeaAndroidDisposableProfile.verify!(spec[:file],spec[:sha],BlueMapIDKalosStartSeal.crypto,2_000_000)
        @verified[id]=true
      rescue StandardError,ScriptError=>e
        Paldea02.fail_at("ATLAS_P13_INPUT_#{id}_SKIPPED",e)
      end
    end
    return false if @verified.empty?
    EventHandlers.add(:on_game_map_setup,:paldea_atlas_p13_2212,proc{|id,map,role| try_map(id,map,role)})
    @bound=true
    Paldea02.note("ATLAS_P13_BOUND maps=#{@verified.keys.join(',')}")
    true
  end
end
AtlasPaldeaQAPreview.bind!
