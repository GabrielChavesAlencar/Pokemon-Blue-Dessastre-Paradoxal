# Compatibility only when native require("json") is unavailable.
# Exact SHA-verified finale JSON bytes map to pre-serialized primitive data.
# No eval, no parser for arbitrary files; unknown data fails closed.
unless defined?(JSON) && JSON.respond_to?(:parse)
  module JSON
    def self.clone_primitive(v)
      case v
      when Hash;v.each_with_object({}){|(k,x),h|h[clone_primitive(k)]=clone_primitive(x)}
      when Array;v.map{|x|clone_primitive(x)}
      when String;v.dup
      else;v
      end
    end
    def self.parse(text,*args)
      raise ArgumentError,"verified finale JSON bytes required" unless text.is_a?(String)
      raise "native crypto unavailable" unless defined?(BlueMapIDKalosStartSeal) && BlueMapIDKalosStartSeal.respond_to?(:crypto)
      digest=BlueMapIDKalosStartSeal.crypto.sha256(text.b)
      value=MapIDGalarVerifiedFinaleJsonData::TABLE[digest]
      # Windows text reads normalize CRLF. Accept only the exact reverse of
      # this deterministic conversion when its SHA matches a signed entry.
      # No generic parser, arbitrary whitespace normalization or unknown JSON.
      if !value && text.include?("\n") && !text.include?("\r")
        raw=text.gsub("\n","\r\n").b
        canonical=BlueMapIDKalosStartSeal.crypto.sha256(raw)
        value=MapIDGalarVerifiedFinaleJsonData::TABLE[canonical]
      end
      raise ArgumentError,"unknown/unverified JSON payload #{digest}" unless value
      clone_primitive(value)
    end
  end
end

