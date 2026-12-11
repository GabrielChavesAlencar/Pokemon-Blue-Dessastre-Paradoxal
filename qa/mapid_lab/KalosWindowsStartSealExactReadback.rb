# QA-only native New Game admission: no writes, no installer, no Continue hooks.
# Loading the code alone does not activate Kalos; a genuine compiler must
# furnish the independently authenticated receipt digest and compiled files.
module BlueMapIDKalosStartSeal
  MANIFEST = "Data/blue-kalos-win-r04-native-boot.txt".freeze
  TAG = "BLUE_KALOS_WIN_R05_NATIVE_BOOT_V1".freeze
  SPAWN = [5000,2,1,2].freeze
  CHAIN = (5000..5010).to_a.freeze
  INDEX = "abed2b5d5968b21443308daf9e3d00575b5841e294bd9dea0baae5b4479ea15b".freeze
  EXPECTED = {
    "Data/MapInfos.rxdata"=>INDEX,
    "Data/Map5008.rxdata"=>"43b9b733cd0c53010e2ef0bdebe1c6ba36327bb452a15c8951c2495f50c9df96",
    "Data/Map5099.rxdata"=>"60d50391aa96e697d3b8c6c60473a8861550143ccfff674dc765bb127f60bcd0",
    "Data/Map5109.rxdata"=>"f6b031340f3635cccfde90207943846547c5e3774081e4b94516fa7f8e94f9f3",
    "Data/Tilesets.rxdata"=>"c307746a66ba7dd2bc8b40f3d007028c940aec08daa806ea3f4a3717c7ec1903",
    "Data/Map5022.rxdata"=>"388dff5bfc9051edab1268d35e0169d7e2344b7ee67d396aaa25407b0c433163",
    "Data/Map5071.rxdata"=>"9be5053344ce84b87639a609e5bb28c468109ccba0ad60769144c6d31c60c33b",
    "Data/Map5110.rxdata"=>"c24f30598ee9a2cfd401f8f164ddb843eb66d7aa9003bdbbc2ce9673ac112b2d",
    "Data/trainers.dat"=>"be0698519ec672aeedd5166a2f546c6aee87758cb11b322eee40a11f2d15defc",
    "Data/trainer_types.dat"=>"c1bdfc1e46b991d2304d889ff28d2ffd04aa3297777eca3cff667a4592d239af",
    "Data/blue-mapid-kalos-r05-stage/KalosCamphrier.rb"=>"4f40d80445471f8a4818483f7f27426e0894a21cc9510fd7d8c6e45ac4ee263b"
  }.freeze
  REQUIRED = (CHAIN.map { |id| "Data/Map#{id}.rxdata" } + [
    "Data/MapInfos.rxdata","Data/Map5099.rxdata","Data/Map5109.rxdata",
    "Data/Tilesets.rxdata","Data/trainers.dat","Data/trainer_types.dat",
    "Data/PluginScripts.rxdata","Data/blue-kalos-opening-battle-ready.txt",
    "Graphics/Tilesets/QA_Kalos_Win_R04_Approved_V2.png",
    "Graphics/Tilesets/QA_Kalos_Win_R05_Approved_V3.png",
    "Data/Map5022.rxdata","Data/Map5071.rxdata","Data/Map5110.rxdata","Data/blue-kalos-post-viola-ready.txt",
    "Data/blue-mapid-kalos-r05-stage/KalosCamphrier.rb"
  ]).sort.freeze

  R06_PACKET = {
    "Data/Map5022.rxdata"=>"9aeba88afe1129798963d1f90fb1fc12dcbea7524b1449954403181576f4df64",
    "Data/Map5106.rxdata"=>"1828d7b21493c579d1bdea3591646435994ee7600e6fcf867b80a4e4cf44693a",
    "Data/Map5110.rxdata"=>"538163997e393b872ee3034077526f2a526bea21260e52597fc3ae758edd2dff",
    "Data/Map5111.rxdata"=>"fd4dc5120cb298e38b5fd54773154190e2cdfdd85db3b318cd0ccfd2770835b0",
    "Data/Map5112.rxdata"=>"fa963f48e0aa18ab9a588eee512c9248fe9b67c046dba8ac439c48b37a0d857b",
    "Data/Map5139.rxdata"=>"b67d421c4c40857823e9f32703adeba09ba8aa611aa9aa1bc8659659ca529faf",
    "Data/Tilesets.rxdata"=>"84ac2f01bb389f2fbd534464c96a05559babd3df65181befc642c70e52675e4e",
    "Graphics/Tilesets/QA_Kalos_R06_5022.png"=>"1e99ae46b90d77fb1d17084bf9a29aacb0cb1207b7f5e93b26ef9b3cb32c5220",
    "Graphics/Tilesets/QA_Kalos_R06_5106.png"=>"06fdfe8283a9eacbe9698a6ec69086bfac0c1f47b245105273f40720acd9a219",
    "Graphics/Tilesets/QA_Kalos_R06_5111.png"=>"9b424892b6d575c1b767610ff37cd6539c6856d6aa787eb95714ab9b42bb8123",
    "Graphics/Tilesets/QA_Kalos_R06_5112.png"=>"c2265908b1f8eacb5db54e8bd3c2c81ffe85813ca27f4cbc0c525abf6fd69d92",
    "Graphics/Tilesets/QA_Kalos_R06_5139.png"=>"d6f465f4b5a1df1c1241603bf30c1e2fc205bdb9fe46f4393c04639a73dbaa62",
    "Data/blue-mapid-kalos-r05-stage/KalosCamphrier.rb"=>"ec44cc8f4c5d1e002cf23836cbfbf182be7a56eee64c86665d715b91fa40c49e"
  }.freeze

  def self.r06_walk?
    ENV["BLUE_MAPID_R06_WALK"]=="1"
  end

  def self.safe_file?(path)
    # All supported paths are fixed relative names, not user data or save paths.
    cursor = Dir.pwd
    path.split("/").each do |part|
      cursor = File.join(cursor, part)
      return false if File.symlink?(cursor)
    end
    File.file?(path)
  end

  def self.crypto
    # Existing authenticated Windows Hoenn seal has a reviewed pure Ruby SHA
    # implementation; the embedded MKXP runtime need not supply digest gems.
    return nil unless defined?(BlueMapIDHoennReleaseDigests) &&
      BlueMapIDHoennReleaseDigests.respond_to?(:self_test!) &&
      BlueMapIDHoennReleaseDigests.self_test!
    BlueMapIDHoennReleaseDigests
  end

  def self.exact_trainer?
    return false unless defined?(GameData::Trainer) && defined?(GameData::TrainerType)
    type = GameData::TrainerType.try_get(:BLUE_KALOS_VIOLA)
    record = GameData::Trainer.try_get(:BLUE_KALOS_VIOLA,"Viola",0)
    return false unless type && record
    professor=GameData::Trainer.try_get(:BLUE_KALOS_SYCAMORE,"Sycamore",0)
    return false unless professor && professor.pokemon.map { |row| row.values_at(:species,:level) }==[[:BULBASAUR,10],[:CHARMANDER,10],[:SQUIRTLE,10]]
    record.pokemon.map { |row| row.values_at(:species,:level,:moves) }==[
      [:SURSKIT,10,[:QUICKATTACK,:BUBBLE,:WATERSPORT]],
      [:VIVILLON,12,[:HARDEN,:INFESTATION,:TACKLE]]
    ]
  end

  def self.read_authenticated_files(expected)
    h=crypto
    return nil unless h && expected.is_a?(String) && (/\A[0-9a-f]{64}\z/ =~ expected) &&
      ready_files? && safe_file?(MANIFEST) && File.size(MANIFEST)<(r06_walk? ? 6500 : 3500)
    bytes=File.binread(MANIFEST)
    return nil unless h.sha256(bytes)==expected
    lines=bytes.split("\n",-1)
    return nil unless lines.shift==TAG && lines.shift=="legacy_doors=20" &&
                      lines.shift=="map_count=991" && lines.pop==""
    files=lines.map { |line| line.split("=",2) }
    required=r06_walk? ? (REQUIRED|R06_PACKET.keys).sort : REQUIRED
    expected_hashes=r06_walk? ? EXPECTED.merge(R06_PACKET) : EXPECTED
    return nil unless files.map(&:first)==required
    by_name=files.to_h
    return nil unless expected_hashes.all? { |file, d| by_name[file]==d }
    image={}
    files.each do |file,d|
      return nil unless d && (/\A[0-9a-f]{64}\z/ =~ d) && safe_file?(file)
      raw=File.binread(file)
      return nil unless h.sha256(raw)==d
      image[file.freeze]=raw.freeze
    end
    return nil unless exact_trainer? && defined?(BlueKalosOpeningBattle) && BlueKalosOpeningBattle.ready?
    [expected.dup.freeze,bytes.freeze,image.freeze].freeze
  rescue StandardError, LoadError
    nil
  end

  def self.ready_files?
    !File.exist?("Data/blue-compile-request.txt") &&
      safe_file?("Data/blue-kalos-post-viola-ready.txt") && BlueKalosPostViola.ready?
  end

  # The first native bind hashes every byte. Every later query rereads the
  # same files and compares exact binary strings; there are no timestamp,
  # length or sampling shortcuts. The frozen baseline never leaves memory.
  def self.verified_manifest?(expected)
    snap=@authenticated_image
    snap && expected==snap[0] && ready_files? && safe_file?(MANIFEST) &&
      File.binread(MANIFEST)==snap[1] &&
      snap[2].all? { |file, raw| safe_file?(file) && File.binread(file)==raw } &&
      exact_trainer? && defined?(BlueKalosOpeningBattle) && BlueKalosOpeningBattle.ready?
  rescue StandardError, LoadError
    false
  end

  def self.actor_path?
    index=load_data("Data/MapInfos.rxdata")
    return false unless index.is_a?(Hash) && index.size==991 &&
                        (CHAIN+[5022,5071,5099,5109,5110]).all? { |id| index.key?(id) }
    story = {5001=>[101,"KALOS_MOTHER",5,3,"BlueKalosOpening.mother"],
             5004=>[101,"KALOS_PLAZA_STARTER",10,9,"BlueKalosOpening.aquacorde_plaza"],
             5010=>[211,"KALOS_VIOLA",11,2,"BlueKalosOpeningBattle.viola"],
             5071=>[302,"KALOS_PROF_SYCAMORE",10,3,"BlueKalosPostViola.sycamore"]}
    return false unless story.all? { |mid,(id,name,x,y,call)|
      event=load_data("Data/Map#{mid}.rxdata").events[id]
      event && [event.id,event.name,event.x,event.y]==[id,name,x,y] &&
        event.pages.size==1 && event.pages[0].trigger==0 &&
        event.pages[0].list.map { |c| [c.code,c.parameters] }==[[355,[call]],[0,[]]]
    }
    start=load_data("Data/Map5000.rxdata")
    return false unless start.width==9 && start.height==6 &&
                        start.events.values.none? { |e| [e.x,e.y]==[2,1] }
    gate=load_data("Data/Map5008.rxdata").events[4]
    gate && gate.pages.size==1 && gate.pages[0].trigger==1 &&
      gate.pages[0].list[0].code==111 &&
      gate.pages[0].list[0].parameters==[12,"BlueKalosPostViola.r04_open?"] &&
      gate.pages[0].list[1].code==201 &&
      gate.pages[0].list[1].parameters==[0,5109,15,54,8,0]
  rescue StandardError
    false
  end

  # The only intended caller is the separately pinned native QA compiler.
  # A failed seal must not register any availability or alter saved metadata.
  def self.bind!(receipt_sha256)
    @receipt_sha256=@authenticated_image=nil
    image=read_authenticated_files(receipt_sha256)
    return false unless image && actor_path? &&
                        defined?(BlueKalosOpening) && defined?(BlueKalosPostViola)
    BlueKalosOpening.singleton_class.prepend(PhysicalEvents) unless
      BlueKalosOpening.singleton_class.ancestors.include?(PhysicalEvents)
    @authenticated_image=image
    @receipt_sha256=image[0]
    true
  end

  def self.verified_spawn
    return nil unless @receipt_sha256 && verified_manifest?(@receipt_sha256) && actor_path?
    SPAWN
  end

  module PhysicalEvents
    def choose_starter(status)
      # Existing old saves and visiting parties continue to use their old
      # behavior. No save loader may synthesize a fresh starter receipt.
      regions = BlueKalosOpening.regional_state
      return super unless regions && regions["mapid_physical_prologue"].is_a?(Hash) &&
                                    regions["mapid_physical_prologue"]["region"]=="KALOS"
      pending = BlueMapIDLabRegionalStart.prologue_pending?("KALOS")
      return false unless pending && BlueMapIDKalosStartSeal.verified_spawn &&
                          defined?($game_map) && $game_map && $game_map.map_id==5004
      result=super
      if result && !BlueMapIDLabRegionalStart.record_prologue_starter!("KALOS",$player.party.first)
        raise "Recibo do parceiro de Aquacorde divergente; não grave essa partida de teste."
      end
      result
    end

    def mother
      result=super
      regions=BlueKalosOpening.regional_state
      local=BlueKalosOpening.flags
      if result && regions && local && local["letter_delivered"]==true &&
          defined?($game_map) && $game_map && $game_map.map_id==5001 &&
          BlueMapIDLabRegionalStart.prologue_in_progress?("KALOS")
        BlueMapIDLabRegionalStart.finish_prologue!("KALOS")
      end
      result
    end
  end
end
