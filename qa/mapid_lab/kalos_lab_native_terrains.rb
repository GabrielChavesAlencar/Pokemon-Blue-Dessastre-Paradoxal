# KLR05: native MapFactory loads for only the staged Kalos terrain.
module BlueMapIDComposedQA
  def self.need(ok,msg); raise msg unless ok; end
  def self.run
    profile = File.realpath(ENV.fetch("BLUE_MAPID_PROFILE"))
    saves = File.realpath(File.join(profile,"saves"))
    need(File.dirname(saves).downcase == profile.downcase && Dir.empty?(saves),"scratch profile drift")
    Game.initialize
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    need(Settings::LANGUAGES.size <= 1,"unexpected language selector")
    Game.set_up_system
    Game.start_new
    need(!$DEBUG && $map_factory && $game_map,"native setup unavailable")
    infos=load_data("Data/MapInfos.rxdata")
    ids=File.binread("Data/blue-mapid-klr05-ids.txt").split(",").map { |n| Integer(n,10) }
    need(ids==ids.uniq.sort && ((5000..5010).to_a-ids).empty? && ids.all? { |n| n.between?(5000,5164) },
         "invalid planned terrain list")
    need(infos.size==207+ids.size && (ids-infos.keys).empty?,"missing entry in combined native MapInfos")
    visited=ids.map do |id|
      File.binwrite(File.join(profile,"stage.txt"),"native map setup #{id}")
      raw=load_data(sprintf("Data/Map%03d.rxdata",id))
      need(raw.events.empty? && raw.encounter_list.empty?,"staged terrain is not inert #{id}")
      $map_factory.setup(id)
      loaded=$game_map
      need(loaded.map_id==id && [loaded.width,loaded.height]==[raw.width,raw.height] &&
           loaded.tileset_name==$data_tilesets.fetch(raw.tileset_id).tileset_name && loaded.events.empty?,"native map identity failed #{id}")
      id
    end
    need(visited==ids && Dir.empty?(saves),"missing native load or unexpected save")
    File.binwrite(File.join(profile,"terrain.txt"),([ENV.fetch("BLUE_MAPID_NONCE")] + visited).join(","))
  end
end


begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueMapIDNativeNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueMapIDNativeNoModal)
  PluginManager.runPlugins
  BlueMapIDComposedQA.run
rescue Exception => e
  note=([e.class.to_s,e.message]+Array(e.backtrace).first(8)).join("\n")
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"stage.txt"),note)
  warn note
  exit! 1
end
exit
