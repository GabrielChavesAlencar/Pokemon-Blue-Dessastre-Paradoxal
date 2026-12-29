# encoding: UTF-8
# User-provided, native-format Galar overworld charsets. Do not replace generic art.
module MapIDGalarMajorOverworld
  extend self
  # map,event => [gym owner label, exact event key, source cell, approved previous graphics, unique art]
  ROWS={
    [7024,9701]=>["First Gym","sonia",[15,9],%w[NPC_XY_Scientist_Woman],"Sonia"],
    [7025,9703]=>["First Gym","magnolia",[11,12],%w[NPC_SWSH_Docotr_Woman],"Magnolia"],
    [7012,9704]=>["First Gym","hop",[40,18],%w[NPC_SWSH_Youngster],"Hop"],
    [7104,9711]=>["First Gym","ceremony",[20,12],%w[NPC_SWSH_Rose],"Rose"],
    [7003,9730]=>["First Gym","sonia_turf",[11,36],%w[NPC_XY_Scientist_Woman],"Sonia"],
    [7015,9854]=>["Second Gym","hop",[60,13],%w[NPC_SWSH_Youngster],"Hop"],
    [7112,9875]=>["Second Gym","rose",[12,9],%w[NPC_SWSH_Rose],"Rose"],
    [7112,9876]=>["Second Gym","sonia",[14,9],%w[NPC_XY_Scientist_Woman],"Sonia"],
    [7004,9950]=>["Third Gym","hop_brief",[53,44],%w[NPC_SWSH_Youngster],"Hop"],
    [7118,9950]=>["Fourth Gym","rose",[6,11],%w[NPC_SWSH_Rose],"Rose"],
    [7005,9951]=>["Fourth Gym","raihan",[15,15],%w[NPC_SWSH_Raihan NPC_SWSH_LeagueStaff_Man],"Raihan"],
    [7119,9952]=>["Fourth Gym","sonia",[17,6],%w[NPC_SWSH_Sonia NPC_SWSH_Office_Worker_Woman],"Sonia"],
    [7016,9963]=>["Fourth Gym","cara",[11,10],%w[NPC_SWSH_Cara_Liss NPC_XY_Scientist_Woman],"CaraLiss"],
    [7006,9964]=>["Fourth Gym","hop",[27,21],%w[NPC_SWSH_Hop NPC_SWSH_Youngster],"Hop"],
    [7006,9965]=>["Fourth Gym","opal",[27,12],%w[NPC_SWSH_Opal NPC_COLO_Fun_Old_Lady],"Opal"],
    [7006,9967]=>["Fourth Gym","sonia_mural",[36,7],%w[NPC_SWSH_Sonia NPC_SWSH_Office_Worker_Woman],"Sonia"],
    [7123,9977]=>["Fourth Gym","bea",[17,10],%w[NPC_SWSH_Bea NPC_SWSH_Dancer_Woman NPC_SWSH_Black_Belt],"Bea"],
    [7123,9978]=>["Fourth Gym","allister",[17,10],%w[NPC_SWSH_Allister NPC_SWSH_Youngster],"Allister"],
    [7007,9855]=>["Fifth Gym","opal_taxi",[28,11],%w[NPC_SWSH_Opal NPC_COLO_Fun_Old_Lady],"Opal"],
    [7126,9862]=>["Fifth Gym","opal",[17,10],%w[NPC_SWSH_Opal NPC_COLO_Fun_Old_Lady],"Opal"],
    [7005,9864]=>["Fifth Gym","opal_succession",[47,19],%w[NPC_SWSH_Opal NPC_COLO_Fun_Old_Lady],"Opal"],
    [7017,9600]=>["G6-8","hop_route7",[15,15],%w[NPC_SWSH_Hop NPC_SWSH_Youngster NPC_SWSH_LeagueStaff_Man],"Hop"],
    [7128,9601]=>["G6-8","hop_lobby_card",[10,9],%w[NPC_SWSH_Hop NPC_SWSH_LeagueStaff_Man],"Hop"],
    [7131,9608]=>["G6-8","boss6_gordie",[17,10],%w[NPC_SWSH_Gordie NPC_SWSH_Black_Belt NPC_SWSH_LeagueStaff_Man],"Gordie"],
    [7132,9613]=>["G6-8","boss6_melony",[17,10],%w[NPC_SWSH_Melony NPC_B2W2_Madame NPC_SWSH_LeagueStaff_Man],"Melony"],
    [7133,9614]=>["G6-8","sonia_dinner",[12,9],%w[NPC_SWSH_Sonia NPC_SWSH_LeagueStaff_Man],"Sonia"],
    [7008,9615]=>["G6-8","hop_bath",[38,8],%w[NPC_SWSH_Hop NPC_SWSH_Youngster NPC_SWSH_LeagueStaff_Man],"Hop"],
    [7005,9629]=>["G6-8","sonia_hammer",[46,19],%w[NPC_SWSH_Sonia NPC_SWSH_LeagueStaff_Man],"Sonia"],
    [7118,9630]=>["G6-8","register8",[14,8],%w[NPC_SWSH_Raihan NPC_SWSH_LeagueStaff_Man],"Raihan"],
    [7134,9635]=>["G6-8","boss8_raihan",[17,10],%w[NPC_SWSH_Raihan NPC_SWSH_LeagueStaff_Man],"Raihan"],
    [7005,9636]=>["G6-8","sonia_train",[48,19],%w[NPC_SWSH_Sonia NPC_SWSH_LeagueStaff_Man],"Sonia"],
    [7010,9638]=>["G6-8","arrival_wyndon",[10,10],%w[NPC_SWSH_Hop NPC_SWSH_LeagueStaff_Man],"Hop"],
    [7013,9714]=>["First Gym","marvin",[31,20],%w[NPC_DPP_Schoolkid_Boy],"ClassSchoolkidM"],
    [7013,9715]=>["First Gym","peter",[24,20],%w[NPC_DPP_Schoolkid_Boy],"ClassSchoolkidM"],
    [7013,9716]=>["First Gym","hannah",[21,13],%w[NPC_DPP_Schoolkid_Girl],"ClassSchoolkidF"],
    [7013,9717]=>["First Gym","kayleigh",[19,6],%w[NPC_DPP_Schoolkid_Girl],"ClassSchoolkidF"],
    [7014,9723]=>["First Gym","mia",[32,30],%w[NPC_DPP_Pokekid],"ClassPokeKid"],
    [7014,9724]=>["First Gym","rhys",[27,25],%w[NPC_DPP_Pokekid],"ClassPokeKid"],
    [7014,9725]=>["First Gym","shane",[22,20],%w[NPC_DPP_Pokekid],"ClassPokeKid"],
    [7014,9726]=>["First Gym","sunny",[24,10],%w[NPC_DPP_Pokekid],"ClassPokeKid"],
    [7028,9958]=>["Third Gym","caroline",[47,13],%w[NPC_B2W2_Madame],"ClassMadame"],
    [7028,9959]=>["Third Gym","raymond",[15,15],%w[NPC_B2W2_Officer],"ClassPoliceman"],
    [7016,9957]=>["Fourth Gym","diane",[25,38],%w[NPC_B2W2_Backpacker_Woman],"ClassBackpacker"],
    [7016,9958]=>["Fourth Gym","ruth",[17,35],%w[NPC_B2W2_Backpacker_Woman],"ClassBackpacker"],
    [7029,9853]=>["Fifth Gym","judy",[42,10],%w[NPC_COLO_Fun_Old_Lady NPC_SWSH_Beauty],"ClassMadame"],
    [7148,9651]=>["G6-8","galar_route9_owen_1139",[1,5],%w[NPC_B2W2_Musician NPC_SWSH_Musician NPC_SWSH_LeagueStaff_Man],"ClassMusician"],
    [7020,9655]=>["G6-8","galar_route10_douglas_589",[1,1],%w[NPC_B2W2_Hiker NPC_SWSH_Hiker NPC_SWSH_LeagueStaff_Man],"ClassHiker"],
    [7020,9659]=>["G6-8","galar_route10_donald_665",[15,62],%w[NPC_B2W2_Hiker NPC_SWSH_Hiker NPC_SWSH_LeagueStaff_Man],"ClassHiker"],
    [7018,9663]=>["G6-8","galar_route8_barbara_504",[1,1],%w[NPC_B2W2_Backpacker_Woman NPC_SWSH_Backpacker_Woman NPC_SWSH_LeagueStaff_Man],"ClassBackpacker"],
    [7018,9664]=>["G6-8","galar_route8_charles_523",[46,7],%w[NPC_B2W2_Musician NPC_SWSH_Musician NPC_SWSH_LeagueStaff_Man],"ClassMusician"],
    [7018,9666]=>["G6-8","galar_route8_bobby_670",[9,49],%w[NPC_B2W2_Officer NPC_SWSH_Police_Officer NPC_SWSH_LeagueStaff_Man],"ClassPoliceman"]
  }.freeze
  OWNER={"First Gym"=>"MapIDGalarFirstGym","Second Gym"=>"MapIDGalarSecondGym","Third Gym"=>"MapIDGalarThirdGym","Fourth Gym"=>"MapIDGalarFourthGym","Fifth Gym"=>"MapIDGalarFifthGym","G6-8"=>"MapIDGalarSixthEighthGyms"}.freeze
  FINALE={hop_semis:%w[Hop],hotel:%w[Hop],oleana:%w[Oleana],rose_leon_scene:%w[Rose],fourth_leader:%w[Bea Allister],raihan:%w[Raihan],hop_encourage:%w[Hop],return_postwick:%w[Hop],plant_arrive:%w[Oleana],rose:%w[Rose],early_choice:%w[Hop],recovery:%w[Hop],hop_post:%w[Hop],sonia_book:%w[Sonia],brother_weald:%w[Sordward],sonia_scan:%w[Sonia],lab_brothers:%w[Sordward],lab_spy:%w[Sonia],hammerlocke_raid:%w[Raihan],post_plant_unlock:%w[Sonia],brother_plant:%w[Sordward],hero_rescue:%w[Hop],apologies:%w[Shielbert],hop_catches_hero:%w[Hop],hop_final:%w[Hop],story_end:%w[Hop],rare_opal:%w[Opal],rare_raihan:%w[Raihan]}.freeze
  SUPPORT=%w[Sonia Hop Sordward Shielbert].freeze
  CHARACTERS=%w[Allister Bea CaraLiss Gordie Hop Melony Oleana Opal Magnolia Raihan Rose Shielbert Sonia Sordward ClassBackpacker ClassHiker ClassMadame ClassMusician ClassPokeKid ClassPoliceman ClassSchoolkidM ClassSchoolkidF ClassSwimmerM ClassSwimmerF].freeze
  # Supplied standing/walking swimmers remain ready-only; existing submerged water-only sprites are correct.
  RESERVED=%w[ClassSwimmerM ClassSwimmerF].freeze
  BANK=:blue_galar_major_owner_art_scope
  def graphic(key);"BlueGalarAuthor_#{key}";end
  def available(key);@available && @available[key] ? graphic(key) : nil;end
  def script_for(row);"#{OWNER.fetch(row[0])}.interact(self)";end
  def event_name(row);"Galar #{row[0]} #{row[1]}";end
  def exact_row(id,eid,xy,name,code,old)
    row=ROWS[[id,eid]]
    return nil unless row && xy==row[2] && name==event_name(row) && code==script_for(row) && row[3].include?(old)
    row
  end
  def choose(id,eid,xy,name,code,old)
    row=exact_row(id,eid,xy,name,code,old)
    row ? (available(row[4])||old) : old
  end
  module Constructor
    def event(map,id,eid,xy,name,code,sprite=nil,trig=0,patrol=nil)
      replacement=MapIDGalarMajorOverworld.choose(id,eid,xy,name,code,sprite)
      super(map,id,eid,xy,name,code,replacement,trig,patrol)
    end
  end
  # Saved active maps may already contain an older char name. The render accessor
  # authenticates original event ID/name/position and current active graphic/script.
  # It does not alter raw pages, flags, direction, through, movement, or visibility.
  module SavedRender
    def character_name
      old=super
      return old if old.nil? || old.empty? || !@event || !@page
      row=MapIDGalarMajorOverworld::ROWS[[@map_id,@event.id]]
      return old unless row && @page.graphic && @page.graphic.character_name==old && row[3].include?(old)
      command=@page.list && @page.list.find{|c|c.code==355}
      return old unless command && command.parameters && command.parameters.size==1
      MapIDGalarMajorOverworld.choose(@map_id,@event.id,[@event.x,@event.y],@event.name,command.parameters[0],old)
    end
  end
  def with_scope(names)
    before=Thread.current[BANK];Thread.current[BANK]=names
    begin;yield;ensure;Thread.current[BANK]=before;end
  end
  module FinaleOwner
    def sprite_for(key)
      choices=MapIDGalarMajorOverworld::FINALE[key]
      return super unless choices && mounted? && @groups && @groups.values.any?{|g|!g[:external] && g[:keys].include?(key)}
      MapIDGalarMajorOverworld.with_scope(choices){super}
    end
    def support_sprite(key)
      return super unless MapIDGalarMajorOverworld::SUPPORT.include?(key) && mounted? && @visual_plan && @visual_plan.values.any?{|p|p["actors"].any?{|a|a["sprite_key"]==key}}
      MapIDGalarMajorOverworld.with_scope([key]){super}
    end
    def discover_sprite(key)
      scope=Thread.current[MapIDGalarMajorOverworld::BANK]
      if scope && scope.include?(key)
        hit=MapIDGalarMajorOverworld.available(key)
        return hit if hit
      end
      super
    end
  end
  module LateFinale
    def mount_finale!(*a,**kw,&b)
      result=super
      MapIDGalarMajorOverworld.bind_finale! if result
      result
    end
  end
  def prepend_once(type,mod);type.prepend(mod) unless type.ancestors.include?(mod);end
  def bind_finale!
    return false unless defined?(MapIDGalarFinaleMount) && MapIDGalarFinaleMount.respond_to?(:sprite_for)
    prepend_once(MapIDGalarFinaleMount.singleton_class,FinaleOwner);true
  end
  def activate!
    return false unless defined?(MapIDGalarFirstGym) && defined?(MapIDGalarPostG5Bridge) && defined?(Game_Event)
    @available=CHARACTERS.each_with_object({}){|k,h|h[k]=true if File.file?("Graphics/Characters/#{graphic(k)}.png")}
    prepend_once(MapIDGalarFirstGym.singleton_class,Constructor)
    prepend_once(Game_Event,SavedRender)
    prepend_once(MapIDGalarPostG5Bridge.singleton_class,LateFinale)
    bind_finale! if defined?(MapIDGalarFinaleMount) && MapIDGalarFinaleMount.mounted?
    Paldea02.note("MAPID_GALAR_MAJOR_OVERWORLD_READY #{@available.size}/#{CHARACTERS.size} owners=#{ROWS.size} finale=#{FINALE.size} reserved=#{RESERVED.size}")
    true
  end
  module Boot
    def note(msg)
      r=super
      MapIDGalarMajorOverworld.activate! if msg.to_s.start_with?("PALDEA_FASTBOOT_FINISH")
      r
    end
  end
end
Paldea02.singleton_class.prepend(MapIDGalarMajorOverworld::Boot) unless Paldea02.singleton_class.ancestors.include?(MapIDGalarMajorOverworld::Boot)

