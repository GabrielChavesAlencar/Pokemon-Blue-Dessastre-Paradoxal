# Bind the approved scratch Route 5/Hulbury pair and two story contacts.
# No code runs on require; no menu change, save write or restaurant unlock.
require "digest"
require "json"

module BlueGalarHulburyScratchHost
  IDS={nessa_lighthouse:7521,hop_after_nessa:7522}.freeze
  def self.prepare(cast:,cast_pin:,doors:,doors_pin:,contacts:,contacts_pin:,owner:,attest_role:,
                   forward_action:,west_action:,route_leave:,water_badge:,dialogue:,isolated:,attest_lunch:nil)
    return nil unless [owner,attest_role,forward_action,west_action,route_leave,water_badge,dialogue,isolated].all?{|p|p.is_a?(Proc)} &&
      isolated.call==true
    a=decode(cast,cast_pin)
    b=decode(doors,doors_pin)
    c=decode(contacts,contacts_pin)
    return nil unless a&&b&&c&&a["schema"]=="mapid-galar-g03-hulbury-cast-scratch-v1"&&
      a.values_at("map","actor_ids","restaurant_open","mount_permitted","native","installer")==
        [7004,IDS.transform_keys(&:to_s),false,false,false,false]&&
      b["schema"]=="mapid-galar-g03-route5-hulbury-east-action-scratch-v1"&&
      b.values_at("from","to","source_stand","destination_stand","western_return_compiled","restaurant_open","mounted","native","installer")==
        [7015,7004,[82,14],[1,31],true,false,false,false,false]&&
      a["west_action_map_sha256"]==b["hulbury_candidate_sha256"]&&
      a["story_contact_candidate_sha256"]==contacts_pin&&
      a["candidate_map_sha256"]==c["map_sha256"]&&
      [b["route5_candidate_sha256"],c["map_sha256"],c["role_sha256"],c["atlas_sha256"]].all?{|h|hex?(h)}
    link=Link.new(isolated)
    ready=link.method(:ready?).to_proc
    pins={route5:b["route5_candidate_sha256"],hulbury:c["map_sha256"]}.freeze
    as_role=->(m,role,pin){pin==cast_pin&&pins.key?(role)&&attest_role.call(m,role,pins.fetch(role))==true}
    bridge=BlueGalarHulburyArrival.prepare(cohort:cast_pin,owner:owner,verify_role:as_role,
      action:forward_action,return_action:west_action,route_leave:route_leave,outer_ready:ready)
    return nil unless bridge
    controller=BlueGalarHulburyNativeContacts.prepare(payload:contacts,pin:contacts_pin,actor_ids:IDS,
      owner:owner,arrival:bridge.method(:arrived?).to_proc,water_badge:water_badge,dialogue:dialogue,
      outer_ready:ready,attest_lunch:attest_lunch,verify_map:->(m,geometry,seats){
        geometry==c.values_at("map_sha256","role_sha256","atlas_sha256")&&seats.keys.sort==IDS.keys.sort&&
          as_role.call(m,:hulbury,cast_pin)
      })
    return nil unless controller
    link.define(bridge,controller)
  rescue StandardError
    nil
  end
  def self.hex?(h);h.is_a?(String)&&h.match?(/\A[a-f0-9]{64}\z/);end
  def self.decode(raw,pin)
    return nil unless raw.is_a?(String)&&raw.bytesize.between?(1,12000)&&hex?(pin)&&Digest::SHA256.hexdigest(raw)==pin
    h=JSON.parse(raw)
    h if h.is_a?(Hash)
  end
  private_class_method :hex?,:decode

  class Link
    def initialize(isolated);@isolated=isolated;end
    def define(bridge,contacts);@bridge,@contacts=bridge,contacts;self;end
    def ready?;@mounted==true&&@isolated.call==true;end
    # Caller starts or confirms the single shared stock transfer observer.
    def mount!(ensure_transit:)
      return false if @started||!@bridge||!@contacts||!ensure_transit.is_a?(Proc)||@isolated.call!=true
      @started=true
      return false unless @bridge.bind! == true && ensure_transit.call==true
      return false unless BlueGalarHulburyArrival.publish!(@bridge)==true&&
        BlueGalarHulburyNativeContacts.publish!(@contacts)==true
      @mounted=true
    rescue StandardError
      false
    end
  end
  private_constant :Link
end
