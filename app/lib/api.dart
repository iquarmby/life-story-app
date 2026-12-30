import 'dart:convert';
import 'dart:math';
import 'dart:typed_data';
import 'package:http_parser/http_parser.dart';
import 'package:http/http.dart' as http;

String requestKey() {
  final random = Random.secure();
  return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replaceAllMapped(
    RegExp('[xy]'),
    (m) => (m[0] == 'x' ? random.nextInt(16) : 8 + random.nextInt(4))
        .toRadixString(16),
  );
}

class Project {
  final String id;
  final int revision;
  final String name;
  const Project(this.id, this.revision, [this.name = ""]);
}

class LocalApi {
  final String token;
  const LocalApi(this.token);

  Future<Uint8List> audio(String path) async {
    final req =
        http.Request("GET", Uri.http("127.0.0.1:8000", "/v1/projects$path"))
          ..followRedirects = false
          ..headers["Authorization"] = "Bearer $token";
    final response = await http.Response.fromStream(
      await req.send().timeout(const Duration(seconds: 20)),
    );
    if (response.statusCode != 200 && response.statusCode != 202) {
      throw StateError("Unavailable");
    }
    return response.bodyBytes;
  }

  Future<String> job(String id, {bool cancel = false}) async {
    final req =
        http.Request(
            cancel ? "POST" : "GET",
            Uri.http(
              "127.0.0.1:8000",
              "/v1/jobs/$id${cancel ? "/cancel" : ""}",
            ),
          )
          ..followRedirects = false
          ..headers["Authorization"] = "Bearer $token";
    final response = await http.Response.fromStream(
      await req.send().timeout(const Duration(seconds: 12)),
    );
    return jsonDecode(response.body)["state"] as String;
  }

  Future<List<Project>> projects() async {
    final req = http.Request("GET", Uri.http("127.0.0.1:8000", "/v1/projects"))
      ..followRedirects = false
      ..headers["Authorization"] = "Bearer $token";
    final response = await http.Response.fromStream(
      await req.send().timeout(const Duration(seconds: 12)),
    );
    return (jsonDecode(utf8.decode(response.bodyBytes)) as List)
        .map((e) => Project(e["id"], e["revision"], e["name"]))
        .toList();
  }

  Future<String> upload(Project p, List<int> data, String key) async {
    final req =
        http.MultipartRequest(
            "POST",
            Uri.http("127.0.0.1:8000", "/v1/projects/${p.id}/recordings"),
          )
          ..followRedirects = false
          ..headers.addAll({
            "Authorization": "Bearer $token",
            "Idempotency-Key": key,
          })
          ..fields["revision"] = p.revision.toString()
          ..files.add(
            http.MultipartFile.fromBytes(
              "audio",
              data,
              filename: "answer.webm",
              contentType: MediaType("audio", "webm"),
            ),
          );
    final r = await http.Response.fromStream(
      await req.send().timeout(const Duration(seconds: 75)),
    );
    if (r.statusCode != 200) {
      throw StateError("Upload rejected");
    }
    return jsonDecode(r.body)["asset"] as String;
  }

  Future<Map<String, dynamic>> send(
    String method,
    String path,
    Map<String, Object> body,
    String key,
  ) async {
    final request =
        http.Request(method, Uri.http('127.0.0.1:8000', '/v1/projects$path'))
          ..followRedirects = false
          ..headers.addAll({
            'Authorization': 'Bearer $token',
            'Content-Type': 'application/json',
            'Idempotency-Key': key,
          })
          ..body = jsonEncode(body);
    final response = await http.Response.fromStream(
      await request.send().timeout(const Duration(seconds: 12)),
    );
    if (response.statusCode != 200 && response.statusCode != 202) {
      throw StateError('Request rejected');
    }
    return jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>;
  }
}
