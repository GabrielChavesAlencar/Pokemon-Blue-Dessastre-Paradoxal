# Cosmetic only. No authored objects, map changes, portraits, save writes, or new links.
module PaldeaTownNpcCosmetics
  TARGETS={
    [8005,7]=>["Paldea: Gym Trainer Marti [QA]","trainer_PALDEA_QA_IONO_FAN","BluePaldeaAuthor_StudentBoy",[47,56]],
    [8005,9]=>["Paldea: Gym Trainer Michael [QA]","trainer_PALDEA_QA_IONO_FAN","NPC_SV_Delinquent",[35,65]],
    [8009,7]=>["Paldea: Santiago the student [QA]","trainer_PALDEA_QA_MEDALI_STUDENT","BluePaldeaAuthor_StudentBoy",[34,33]],
    [8009,8]=>["Paldea: Gisela the student [QA]","trainer_PALDEA_QA_MEDALI_SCHOOLGIRL","NPC_SV_Schoolkid_Girl",[31,34]],
    [8009,9]=>["Paldea: Adara the student [QA]","trainer_PALDEA_QA_MEDALI_SCHOOLGIRL","NPC_ORAS_Schoolgirl",[40,33]],
    [8009,14]=>["Paldea: Waiter at Treasure Eatery [QA]","PaldeaQAMedaliHost","BluePaldeaAuthor_MedaliWaiter",[118,12]],
    [8010,4]=>["Paldea: Gym Trainer Emily [QA]","trainer_PALDEA_QA_ALFORNADA_TRAINER","NPC_SV_Schoolkid_Girl",[44,29]],
    [8010,5]=>["Paldea: Gym Trainer Rafael [QA]","trainer_PALDEA_QA_ALFORNADA_TRAINER","NPC_SV_Delinquent",[49,30]],
    [8011,3]=>["Paldea: MC Sledge stage welcome [QA]","trainer_PALDEA_QA_MONTENEVERA_TRAINER","BluePaldeaAuthor_Musician",[25,36]],
    [8011,5]=>["Paldea: Tas warm-up [QA]","trainer_PALDEA_QA_MONTENEVERA_TRAINER","NPC_SV_Youngster",[28,35]],
    [8011,6]=>["Paldea: Lani warm-up [QA]","trainer_PALDEA_QA_MONTENEVERA_TRAINER","NPC_SV_Ace_Trainer_Woman",[30,35]],
    [8011,7]=>["Paldea: MC Sledge warm-up [QA]","trainer_PALDEA_QA_MONTENEVERA_TRAINER","BluePaldeaAuthor_Musician",[33,35]],
    [8003,3]=>["Paldea: Cortondo registration [QA]","PaldeaQACortondoStaff","NPC_SV_Office_Woman",[92,9]],
    [8004,2]=>["Paldea: Artazon Sunflora registration [QA]","PaldeaQACortondoStaff","NPC_SV_Office_Woman",[26,38]],
    [8006,4]=>["Paldea: Reception escort to Kofu's court [QA]","PaldeaQACascarrafaDesk","NPC_SV_Office_Woman",[87,9]],
    [8007,1]=>["Paldea: Kofu's market apprentice [QA]","trainer_PALDEA_QA_HUGO","NPC_SV_Delinquent",[29,41]],
    [8007,3]=>["Paldea: Hoenn wakame auction [QA]","PaldeaQAMarketHost","NPC_SV_Office_Worker_Man",[33,41]],
    [8010,3]=>["Paldea: Dendra and Medicham [QA]","PaldeaQAAlfornadaCoach","NPC_SV_Bodybuilder_Woman",[42,27]],
    [8063,4]=>["Paldea: Mossui Community Center caretaker [QA]","PaldeaQAMossuiCaretaker","NPC_SV_Caretaker",[45,10]],
    [8081,3]=>["Paldea: Blueberry Terarium reception [QA]","PaldeaQABlueberryReception","NPC_SV_Ace_Trainer_Woman",[33,32]],
    [8081,4]=>["Paldea: Blueberry campus reception [QA]","PaldeaQABlueberryReception","NPC_SV_Office_Woman",[34,34]],
    [8083,2]=>["Paldea: Coastal first outdoor lesson [QA]","PaldeaQACoastalInstructor","NPC_SV_Ace_Trainer_Woman",[23,43]],
    [8083,7]=>["Paldea: Coastal Plaza trial reception [QA]","PaldeaQABlueberryReception","NPC_SV_Office_Worker_Man",[12,22]],
    [8009,13]=>["Paldea: Medali gym reception [QA]","PaldeaQAMedaliHost","NPC_SV_Office_Woman",[79,9]],
    [8010,7]=>["Paldea: Alfornada gym reception [QA]","PaldeaQAMedaliHost","NPC_SV_Office_Woman",[94,9]],
    [8011,9]=>["Paldea: Montenevera gym reception [QA]","PaldeaQAMedaliHost","NPC_SV_Office_Woman",[77,9]],
    [8041,3]=>["Paldea: Glaseado gym reception [QA]","PaldeaQAMedaliHost","NPC_SV_Office_Woman",[16,7]],
    [8006,1]=>["Paldea: Kofu's forgotten wallet [QA]","PaldeaQACascarrafaDesk","NPC_SV_Office_Worker_Man",[34,42]],
    [8040,3]=>["Paldea: Start Snow Slope Run [QA]","PaldeaQAAlfornadaCoach","NPC_SV_Backpacker",[38,8]],
  }.transform_values { |r| r[3].freeze; r.freeze }.freeze
  ART={
    "BluePaldeaAuthor_MedaliWaiter"=>"a309e143a1d990ebba84b935e555f727fbc23f645f857fd20797a073bdf37088",
    "BluePaldeaAuthor_Musician"=>"c4d5c39b0e3e04555693f4171ad842dc7bffccfa38ddf39622f74a0ebc8ba198",
    "BluePaldeaAuthor_StudentBoy"=>"734f92065fbd8324896def001899eeaddcb5d2e6054ed731dcbf9e47be82752e",
    "NPC_ORAS_Schoolgirl"=>"bc803e1937f47c09d769cf00cc869251fe784261a1f1952850282abf6114322f",
    "NPC_SV_Ace_Trainer_Woman"=>"c058a74ba0a2a7d7361abfb1bc0629d534bbc27168af802bdd21ededa2a3f91c",
    "NPC_SV_Backpacker"=>"79f405e61a2d72ffa39167653b9b699d71a5a32847774da94a14c6ad1c51010f",
    "NPC_SV_Bodybuilder_Woman"=>"0d21ee7115b54dfd8fc60081a1ae2beb1e40ce0ae1a88a3f70aab6a934374ff5",
    "NPC_SV_Caretaker"=>"d034644f45944f6c38be241cdfecb83907ccdbd2b4bec8f2de4803a87c5aaaa2",
    "NPC_SV_Delinquent"=>"517377bbc179c2e22f459f675c283c29e5fe3ec1a5f14a7fe958a42316568573",
    "NPC_SV_Office_Woman"=>"9e35df1fb08e2bc30853fa9a1bdaaa3516f3fd2ebbc466d2105a7248c80fd5e2",
    "NPC_SV_Office_Worker_Man"=>"c40a511f241a2a4213ad9b3c22be82574f1a0815767bc24ef4233144060631c8",
    "NPC_SV_Schoolkid_Girl"=>"1ee2337888e1bfeda78c83e8e559bda3ffff3eb52322fc6b4947368856319c4c",
    "NPC_SV_Youngster"=>"c305d0fc6f0779af199d2771136d628f9a256c45fd4336caba01c066cffc05be",
  }.transform_values(&:freeze).freeze
  @available={}
  def self.valid?(name)
    return @available[name] if @available.key?(name)
    @available[name]=begin
      return false unless defined?(BlueMapIDKalosStartSeal)
      path="Graphics/Characters/#{name}.png"
      pin=ART.fetch(name)
      File.file?(path) && !File.symlink?(path) && File.size(path).between?(8,4_000_000) &&
        BlueMapIDKalosStartSeal.crypto.sha256(File.binread(path))==pin
    end
  rescue StandardError
    @available[name]=false
  end
  module EventAppearance
    def character_name
      original=super
      row=PaldeaTownNpcCosmetics::TARGETS[[map_id,id]]
      return original unless row && row[0]==name && row[1]==original && [x,y]==row[3]
      PaldeaTownNpcCosmetics.valid?(row[2]) ? row[2] : original
    rescue StandardError
      original
    end
  end
  def self.install!
    return false unless defined?(Game_Event) && Game_Event.method_defined?(:character_name)
    Game_Event.prepend(EventAppearance) unless Game_Event.ancestors.include?(EventAppearance)
    true
  end
end
PaldeaTownNpcCosmetics.install!
