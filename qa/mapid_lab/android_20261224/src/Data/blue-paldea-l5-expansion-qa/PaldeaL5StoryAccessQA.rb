# Read-only local predicates for annexes. Never writes progression, ride abilities, Pokémon or saves.
module PaldeaL5StoryAccessQA
  MAPID_LEGENDS_PIN="aa6d407ee1ff740e09b26816fb23198b421d55d01795cc795ddfd6ee1e394d6a".freeze
  KLAWF_ANDROID_PIN="36fd4fc28a9d7e0d468785176daced83e6ab616b7ed7f9ac72507f38f871dfef".freeze
  LAKE_PIN="2a8ded367b7983deca75cd50ab91dea095e501d8473a8e1b11a69881760cad37".freeze
  ROOTS=["Data/","Data/blue-paldea-integrated-qa/","Data/blue-paldea-campaign-android/","Data/blue-paldea-opening/"].freeze
  def self.same_method_file?(owner,name,file,pin,line)
    return false unless owner.respond_to?(name)
    method=owner.method(name)
    loc=method.source_location
    return false unless method.owner.equal?(owner.singleton_class) && loc.is_a?(Array) &&
      loc.length==2 && (line.nil? || loc[1]==line) && loc[0].is_a?(String)
    seen=File.expand_path(loc[0])
    rel=ROOTS.map{|p|p+file}.find{|p|seen==File.expand_path(p)}
    return false unless rel
    PaldeaAndroidDisposableProfile.verify!(rel,pin,BlueMapIDKalosStartSeal.crypto,192_000)
    true
  rescue StandardError, ScriptError
    false
  end
  def self.native_legends?
    return @native_legends==true unless @native_legends.nil?
    @native_legends=defined?(PaldeaLegendsTrail) &&
      same_method_file?(PaldeaLegendsTrail,:titan_receipt?,"MapIDLegends.rb",MAPID_LEGENDS_PIN,265) &&
      same_method_file?(PaldeaLegendsTrail,:swim_receipt?,"MapIDLegends.rb",MAPID_LEGENDS_PIN,269) &&
      defined?(PaldeaAndroidCasseroyaRide) &&
      same_method_file?(PaldeaAndroidCasseroyaRide,:install!,"Lake.rb",LAKE_PIN,23)
    @native_legends==true
  end
  def self.allowed?(kind,global)
    return false unless defined?(BlueKalosAndroidBoot) && BlueKalosAndroidBoot.owned? &&
      PaldeaL5ExpansionQA.owned_clone? && global && PaldeaTreasureHunt.briefed?(global)
    case kind
    when :treasure_hunt
      true
    when :paldea_swim_bombirdier
      native_legends? && PaldeaLegendsTrail.swim_receipt?(global)==true
    when :paldea_dash_klawf
      defined?(PaldeaKlawfTrial) && same_method_file?(PaldeaKlawfTrial,:dash_unlocked?,"MapIDKlawf.rb",KLAWF_ANDROID_PIN,nil) &&
        PaldeaKlawfTrial.dash_unlocked?(global)==true
    when :paldea_jump_orthworm
      native_legends? && PaldeaLegendsTrail.titan_receipt?(global,:steel)==true
    when :paldea_climb_dondozo
      native_legends? && PaldeaLegendsTrail.titan_receipt?(global,:dragon)==true
    else
      false
    end
  rescue StandardError, ScriptError
    false
  end
end
