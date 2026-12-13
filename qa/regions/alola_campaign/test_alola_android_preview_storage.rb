# frozen_string_literal: true
require "tmpdir"
require_relative "alola_android_preview"

module SaveData
  SAVE_DIR="outside"
  FILE_PATH="outside/Game.rxdata"
  def self.get_full_path(slot); File.join(SAVE_DIR,slot+".rxdata"); end
  def self.save_to_file(path,data); File.binwrite(path,data); end
  def self.read_from_file(path); File.binread(path); end
end
module Game
  def self.start_new; raise "not used in this storage fixture"; end
end
class PokemonEncounters; end

def need(value)
  raise "Alola QA storage fixture assertion" unless value
end

Dir.mktmpdir("alola-save-test") do |tmp|
  outside=File.join(tmp,"Game.rxdata")
  File.binwrite(outside,"existing normal game save")
  preview=File.join(tmp,"game")
  Dir.mkdir(preview)
  Dir.chdir(preview) do
    Dir.mkdir("Data")
    File.binwrite("Game.ini","test")
    [6010,6027].each { |mid| File.binwrite("Data/Map#{mid}.rxdata","demo") }
    File.binwrite(BlueAlolaAndroidPreview::MARKER,"ULTRA_MOON\n")
    # Use a harmless synthetic row; encounter table parsing has its own tests.
    module AlolaPrimaryZones
      def self.load_table(_path); true; end
    end
    BlueAlolaAndroidPreview.seal_storage!
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,tmp) # simulate plugin resetting it at load time.
    BlueAlolaAndroidPreview.install!
    BlueAlolaAndroidPreview.install_encounters!
    a=SaveData.get_full_path("File A")
    b=SaveData.get_full_path("File A - Rota 1 (Melemele)")
    need(File.dirname(a)==BlueAlolaAndroidPreview.root && File.dirname(b)==BlueAlolaAndroidPreview.root)
    SaveData.save_to_file(a,"first preview save")
    need(SaveData.read_from_file(a)=="first preview save")
    begin
      SaveData.save_to_file(outside,"bad")
      raise RuntimeError,"write escaped"
    rescue RuntimeError => e
      need(e.message.include?("refused external save"))
    end
    begin
      SaveData.get_full_path("../Game")
      raise RuntimeError,"path escaped"
    rescue RuntimeError => e
      need(e.message.include?("bad save slot"))
    end
    link=File.join(BlueAlolaAndroidPreview.root,"Linked.rxdata")
    File.symlink(outside,link)
    begin
      SaveData.get_full_path("Linked")
      raise RuntimeError,"symlink escaped"
    rescue RuntimeError => e
      need(e.message.include?("escaped preview"))
    end
    need(File.binread(outside)=="existing normal game save")
    need(SaveData.get_full_path(SaveData.const_defined?(:OLD_SAVE_SLOT) ? SaveData::OLD_SAVE_SLOT : "Game")!=outside)
  end
end
puts "ALOLA_ANDROID_PREVIEW_STORAGE_ISOLATED_OK"
